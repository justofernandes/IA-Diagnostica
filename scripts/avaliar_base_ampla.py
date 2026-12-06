"""Avalia o classificador com casos reais anotados à mão (base ampla).

Treino: todos os casos de `base_ampla_treino.csv`, exceto os de teste.
Teste: casos reais (survey, forums) cujos sintomas foram anotados à mão.
Nenhum relato de teste aparece no treino (a meta confere o `id_origem`).

O `alpha` é escolhido por validação cruzada estratificada só no treino, e o
teste fica para a medição final, como pede o README. Grava o relatório
`docs/avaliacao_resultados.md` e a matriz `docs/figuras/matriz_confusao_real.png`.

Uso: python -m scripts.avaliar_base_ampla
"""

import argparse
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # gera as figuras sem abrir janela
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.metrics import ConfusionMatrixDisplay, classification_report
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.naive_bayes import BernoulliNB

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from src.modelo import treinar_modelo
from src.motor import calcular_ranking

PASTA_DADOS = RAIZ / "data" / "processed"
PASTA_DOCS = RAIZ / "docs"

ALPHAS = (0.1, 0.5, 1.0, 2.0)
N_DOBRAS = 5
SEMENTE = 42


def carregar_base(pasta: Path = PASTA_DADOS):
    """Lê a base com vazios, a de treino (vazio = 0) e a meta, conferindo o alinhamento."""
    base = pd.read_csv(pasta / "base_ampla.csv", encoding="utf-8")
    binaria = pd.read_csv(pasta / "base_ampla_treino.csv", encoding="utf-8")
    meta = pd.read_csv(pasta / "base_ampla_meta.csv", encoding="utf-8")
    if not (len(base) == len(binaria) == len(meta)):
        raise ValueError("base_ampla, base_ampla_treino e base_ampla_meta têm tamanhos diferentes.")
    if not base["falha"].equals(binaria["falha"]):
        raise ValueError("base_ampla e base_ampla_treino não estão na mesma ordem.")
    return base, binaria, meta


def mascara_teste(meta: pd.DataFrame) -> pd.Series:
    """Teste = casos reais com sintomas anotados à mão."""
    return (meta["tipo"] == "real") & (meta["origem_sintomas"] == "manual")


def conferir_sem_vazamento(meta: pd.DataFrame, teste: pd.Series) -> None:
    """Garante que nenhum relato do teste também esteja no treino."""
    ids_teste = set(meta.loc[teste, "id_origem"].dropna())
    ids_treino = set(meta.loc[~teste, "id_origem"].dropna())
    comuns = ids_teste & ids_treino
    if comuns:
        raise ValueError(f"Há relatos no treino e no teste: {sorted(comuns)[:5]}.")
    if not ids_teste:
        raise ValueError("O conjunto de teste está vazio.")


def intervalo_wilson(acertos: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de confiança de 95% (Wilson) para uma proporção."""
    if total == 0:
        return (0.0, 0.0)
    p = acertos / total
    denominador = 1 + z**2 / total
    centro = (p + z**2 / (2 * total)) / denominador
    margem = z * math.sqrt(p * (1 - p) / total + z**2 / (4 * total**2)) / denominador
    return (max(0.0, centro - margem), min(1.0, centro + margem))


def escolher_alpha(x, y, alphas=ALPHAS, n_dobras=N_DOBRAS, semente=SEMENTE):
    """Escolhe o alpha de maior acurácia na validação cruzada (empate: o mais próximo de 1)."""
    particao = StratifiedKFold(n_splits=n_dobras, shuffle=True, random_state=semente)
    notas = {
        a: float(cross_val_score(BernoulliNB(alpha=a), x, y, cv=particao).mean())
        for a in alphas
    }
    melhor = max(alphas, key=lambda a: (round(notas[a], 4), -abs(a - 1.0)))
    return melhor, notas


def ranking_ficha_completa(modelo, x: pd.DataFrame) -> list[list[str]]:
    """Ranking tratando 0 como ausência, o mesmo formato em que o modelo foi treinado."""
    probabilidades = modelo.predict_proba(x)
    return [[str(c) for c in modelo.classes_[np.argsort(-p, kind="stable")]] for p in probabilidades]


def ranking_entrevista(modelo, x_com_vazios: pd.DataFrame) -> list[list[str]]:
    """Ranking só com as respostas conhecidas (1 = sim, 0 = não), vazio = não sei."""
    rankings = []
    for _, linha in x_com_vazios.iterrows():
        respostas = {s: (None if pd.isna(v) else int(v)) for s, v in linha.items()}
        rankings.append([falha for falha, _ in calcular_ranking(modelo, respostas)])
    return rankings


def acertos_top(rankings: list[list[str]], y: pd.Series, k: int) -> np.ndarray:
    return np.array([real in ranking[:k] for ranking, real in zip(rankings, y)])


def resumir_modo(rankings, y, filtro=None) -> dict:
    """Acurácia (top 1), top 3 e intervalo de confiança, no conjunto todo ou num filtro."""
    top1, top3 = acertos_top(rankings, y, 1), acertos_top(rankings, y, 3)
    if filtro is not None:
        top1, top3 = top1[filtro], top3[filtro]
    n = len(top1)
    return {
        "n": n,
        "top1": top1.mean(),
        "top3": top3.mean(),
        "ic": intervalo_wilson(int(top1.sum()), n),
    }


def principais_confusoes(y_real, previsto, n: int = 5) -> pd.Series:
    erros = pd.Series(list(zip(y_real[y_real.values != previsto], previsto[y_real.values != previsto])))
    return erros.value_counts().head(n) if len(erros) else erros


def avaliar(pasta: Path = PASTA_DADOS) -> dict:
    base, binaria, meta = carregar_base(pasta)
    teste = mascara_teste(meta)
    conferir_sem_vazamento(meta, teste)

    treino_bin, teste_bin = binaria[~teste], binaria[teste]
    teste_vazios = base[teste]
    meta_teste = meta[teste]
    x_treino, y_treino = treino_bin.drop(columns="falha"), treino_bin["falha"]
    x_teste, y_teste = teste_bin.drop(columns="falha"), teste_bin["falha"]

    alpha, notas = escolher_alpha(x_treino, y_treino)
    modelo = treinar_modelo(treino_bin, alpha=alpha, caminho_saida=None)
    baseline = DummyClassifier(strategy="most_frequent").fit(x_treino, y_treino)

    ficha = ranking_ficha_completa(modelo, x_teste)
    entrevista = ranking_entrevista(modelo, teste_vazios.drop(columns="falha"))
    previsto = np.array([r[0] for r in ficha])
    previsto_baseline = baseline.predict(x_teste)

    citam = (x_teste.sum(axis=1) > 0).to_numpy()
    classes = list(modelo.classes_)
    relatorio_classes = pd.DataFrame(
        classification_report(y_teste, previsto, labels=classes, zero_division=0, output_dict=True)
    ).T.loc[classes + ["macro avg"]]

    por_fonte = {
        fonte: resumir_modo(ficha, y_teste, (meta_teste["fonte_facto"] == fonte).to_numpy())
        for fonte in sorted(meta_teste["fonte_facto"].unique())
    }

    return {
        "n_treino": len(treino_bin),
        "n_teste": len(teste_bin),
        "treino_por_tipo": meta.loc[~teste, "tipo"].value_counts().to_dict(),
        "treino_por_origem": meta.loc[~teste, "origem_sintomas"].value_counts().to_dict(),
        "teste_por_falha": y_teste.value_counts().sort_index().to_dict(),
        "alpha": alpha,
        "notas_alpha": notas,
        "baseline": float((previsto_baseline == y_teste).mean()),
        "classe_baseline": str(baseline.predict(x_teste[:1])[0]),
        "ficha": {"todos": resumir_modo(ficha, y_teste), "citam": resumir_modo(ficha, y_teste, citam)},
        "entrevista": {"todos": resumir_modo(entrevista, y_teste), "citam": resumir_modo(entrevista, y_teste, citam)},
        "por_fonte": por_fonte,
        "relatorio_classes": relatorio_classes,
        "confusoes": principais_confusoes(y_teste, previsto),
        "y_teste": y_teste,
        "previsto": previsto,
        "classes": classes,
        "sem_sintoma": int((~citam).sum()),
    }


def pct(valor: float) -> str:
    return f"{valor:.1%}".replace(".", ",")


def celula(resumo: dict) -> str:
    baixo, alto = resumo["ic"]
    return f"{pct(resumo['top1'])} ({pct(baixo)} a {pct(alto)})"


def gerar_relatorio(r: dict) -> str:
    notas = "\n".join(
        f"| {a:g} | {pct(n)}{' (escolhido)' if a == r['alpha'] else ''} |"
        for a, n in r["notas_alpha"].items()
    )
    classes = "\n".join(
        f"| {falha} | {linha['precision']:.2f} | {linha['recall']:.2f} | {linha['f1-score']:.2f} | {int(linha['support'])} |"
        for falha, linha in r["relatorio_classes"].iloc[:-1].iterrows()
    )
    macro = r["relatorio_classes"].loc["macro avg"]
    fontes = "\n".join(
        f"| {fonte} | {m['n']} | {pct(m['top1'])} | {pct(m['top3'])} |" for fonte, m in r["por_fonte"].items()
    )
    confusoes = "\n".join(f"- {real} previsto como {prev}: {n} caso(s)" for (real, prev), n in r["confusoes"].items())
    teste_por_falha = ", ".join(f"{falha}: {n}" for falha, n in r["teste_por_falha"].items())
    ficha, entrevista = r["ficha"], r["entrevista"]

    return f"""# Avaliação do classificador com casos reais

Gerado por `scripts/avaliar_base_ampla.py`. Os números mudam se a base ou os padrões de sintomas mudarem.

## Como foi feita a avaliação

- **Teste:** {r['n_teste']} relatos reais (survey e forums) com sintomas anotados à mão. Por falha: {teste_por_falha}.
- **Treino:** {r['n_treino']} casos da base ampla ({', '.join(f'{v} {k}' for k, v in r['treino_por_tipo'].items())}). Os sintomas vêm de {', '.join(f'{v} {k}' for k, v in r['treino_por_origem'].items())}.
- **Sem vazamento:** nenhum relato de teste está no treino (conferido pelo `id_origem` da meta).
- **Parâmetro:** o `alpha` foi escolhido por validação cruzada estratificada de {N_DOBRAS} dobras só no treino, e o teste só foi usado depois disso.
- **Baseline:** `DummyClassifier` que sempre responde a falha mais frequente do treino ({r['classe_baseline']}).
- **Intervalos:** os valores entre parênteses são intervalos de confiança de 95% (Wilson). Com {r['n_teste']} casos, eles são largos.

### Escolha do alpha (validação cruzada no treino)

| alpha | Acurácia na validação |
| ---: | ---: |
{notas}

## Resultados

Dois modos de usar o modelo:

- **Ficha completa:** cada sintoma não citado vale `0` (ausente), que é como o modelo foi treinado.
- **Modo entrevista:** só as respostas conhecidas entram (1 = sim, 0 = não), e o resto é **não sei**, como o agente faz na conversa.

| Modo | Casos | Acurácia (IC 95%) | Top 3 |
| --- | ---: | ---: | ---: |
| Baseline (falha mais frequente) | {r['n_teste']} | {pct(r['baseline'])} | |
| Ficha completa, todos os casos | {ficha['todos']['n']} | {celula(ficha['todos'])} | {pct(ficha['todos']['top3'])} |
| Ficha completa, casos que citam algum sintoma | {ficha['citam']['n']} | {celula(ficha['citam'])} | {pct(ficha['citam']['top3'])} |
| Modo entrevista, todos os casos | {entrevista['todos']['n']} | {celula(entrevista['todos'])} | {pct(entrevista['todos']['top3'])} |
| Modo entrevista, casos que citam algum sintoma | {entrevista['citam']['n']} | {celula(entrevista['citam'])} | {pct(entrevista['citam']['top3'])} |

Quando um sintoma não é citado, a ficha completa o trata como ausente, informação que o modelo aprendeu a usar no treino, e o modo entrevista o trata como **não sei**. Por isso os dois modos podem dar resultados diferentes.

{r['sem_sintoma']} dos {r['n_teste']} relatos de teste não citam nenhum dos 27 sintomas. Para eles o modelo só tem a probabilidade inicial das falhas, e a acurácia deles é um limite do vocabulário de perguntas, não do classificador.

### Por fonte do relato (ficha completa)

| Fonte | Casos | Acurácia | Top 3 |
| --- | ---: | ---: | ---: |
{fontes}

### Por falha (ficha completa)

| Falha | Precisão | Revocação | F1 | Casos |
| --- | ---: | ---: | ---: | ---: |
{classes}
| **Média macro** | {macro['precision']:.2f} | {macro['recall']:.2f} | {macro['f1-score']:.2f} | {int(macro['support'])} |

### Confusões mais frequentes

{confusoes if confusoes else 'Nenhum erro.'}

A matriz de confusão completa está em `docs/figuras/matriz_confusao_real.png`.

## Limitações

- **Poucos casos de teste.** Uma falha tem entre 9 e 16 relatos, então a acurácia por falha varia bastante.
- **Sintomas do treino e do teste vêm de métodos diferentes.** O treino tem sintomas detectados por palavras (com erros), e o teste tem anotação manual. O modelo aprende o padrão do detector e é testado no padrão manual, o que pode distorcer a medição, em qualquer direção.
- **Sintomas não citados valem `0` no treino.** É uma simplificação já registrada no dicionário de dados e pode enviesar o modelo.
- **Relatos em inglês.** Os relatos de teste são do FACTO. A avaliação não inclui usuários conversando em português com o agente.
"""


def salvar_matriz(r: dict, caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 8))
    ConfusionMatrixDisplay.from_predictions(
        r["y_teste"], r["previsto"], labels=r["classes"], cmap="Blues", ax=ax, colorbar=False
    )
    ax.set(title="Matriz de confusão (casos reais de teste)", xlabel="Falha prevista", ylabel="Falha real")
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)


def executar(pasta: Path = PASTA_DADOS, docs: Path = PASTA_DOCS, gravar: bool = True) -> dict:
    resultado = avaliar(pasta)
    texto = gerar_relatorio(resultado)
    if gravar:
        (docs / "avaliacao_resultados.md").write_text(texto, encoding="utf-8")
        salvar_matriz(resultado, docs / "figuras" / "matriz_confusao_real.png")
    print(texto)
    return resultado


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Avalia o classificador com casos reais anotados.")
    parser.add_argument("--sem-relatorio", action="store_true", help="Só mostra o resumo no terminal.")
    args = parser.parse_args()
    executar(gravar=not args.sem_relatorio)
