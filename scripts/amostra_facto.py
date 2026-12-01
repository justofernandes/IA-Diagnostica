import argparse
import csv
import re
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
FACTO_PADRAO = RAIZ / "data" / "raw" / "FACTO.csv"
SAIDA_AMOSTRA = RAIZ / "data" / "raw" / "facto_amostra_piloto.csv"
SAIDA_COBERTURA = RAIZ / "data" / "raw" / "facto_cobertura_piloto.csv"

SEMENTE_PADRAO = 42
POR_GRUPO_PADRAO = 4  # relatos por combinação de rótulo e fonte

FONTES_REAIS = ("survey", "forums")

# Sintomas candidatos PROVISÓRIOS, só para medir a cobertura na amostra piloto.
# A lista definitiva de perguntas e colunas do CSV é a tarefa #8.
# Os padrões procuram palavras dos relatos em inglês, então são uma estimativa:
# um relato que cita o sintoma conta como evidência de presença (1).
SINTOMAS_CANDIDATOS = {
    "sem_som": r"no sound|no audio|can'?t hear|cannot hear|can not hear|hear nothing|not playing audio|sound (?:is )?not working",
    "microfone_falha": r"micro?phone|\bmic\b",
    "ruido_estranho": r"noise|buzz|\bhum\b|whine|grinding|clicking",
    "bipes_ao_ligar": r"beep",
    "bateria_nao_carrega": r"not charging|doesn'?t charge|won'?t charge|not charge|cannot be fully charged",
    "bateria_descarrega_rapido": r"discharg|drain|battery life|low on battery|dies quickly",
    "desliga_sozinho": r"turns? off|shuts? ?down|shutting down|powers? off|restart|reboot",
    "superaquecimento": r"overheat|too hot|\bhot\b|high temperature|heating",
    "lentidao": r"slow|snail|\blag|sluggish|taking forever|takes? (?:too )?long",
    "travamentos": r"freez|\bhang|unresponsive|crash",
    "nao_liga": r"won'?t (?:turn on|boot|power on|start)|doesn'?t (?:turn on|boot|start)|not (?:turn on|boot|booting|turning on)|no signs? of life|nothing happen",
    "tela_preta": r"black screen|blank screen|no display|no video|screen (?:is )?blank|no image",
    "tela_artefatos": r"artifact|flicker|shak|distort|lines on|glitch",
    "queda_de_quadros": r"frame|stutter|gaming|\bgames?\b",
    "tela_azul": r"blue screen|bsod",
    "erro_de_memoria": r"memory (?:error|stop|failure)|out of memory|\bram\b",
    "sem_internet": r"internet|website|web ?page|no connection|can'?t connect|cannot connect|offline",
    "rede_cai": r"wi-?fi|disconnect|network",
    "periferico_nao_reconhecido": r"\busb\b|\bports?\b|not recognized|mouse|keyboard",
    "problema_disco": r"hard (?:drive|disk)|\bhdd\b|\bssd\b|\bdisk\b|\bdisc\b|storage|boot drive",
    "erro_de_login": r"log ?in|unknown_user|password|credential",
}

# Negações simples de sintomas. Servem para estimar quantos relatos trazem
# evidência de AUSÊNCIA (valor 0), que é raro em relatos de falhas.
NEGACOES = [
    r"\bno (?:error|beeps?|beeping|noise|overheating|blue screen)\b",
    r"\b(?:not|isn'?t|doesn'?t|don'?t) (?:overheat\w*|(?:get|getting) hot|make (?:any )?noise)\b",
    r"\bwithout (?:any )?(?:error|beeps?|noise)\b",
]

COLUNAS_FACTO = {"content", "label", "source"}


def carregar_facto(caminho: str | Path) -> pd.DataFrame:
    """Lê o FACTO (separador ';', aspas soltas) com nomes de colunas do projeto."""
    dados = pd.read_csv(
        caminho,
        sep=";",
        index_col=0,
        quoting=csv.QUOTE_NONE,
        encoding="utf-8",
        keep_default_na=False,
    )
    faltando = COLUNAS_FACTO - set(dados.columns)
    if faltando:
        raise ValueError(f"O FACTO precisa conter as colunas: {', '.join(sorted(faltando))}.")

    dados = dados.rename(
        columns={"content": "relato", "label": "rotulo_origem", "source": "fonte"}
    )
    for coluna in ("relato", "rotulo_origem", "fonte"):
        dados[coluna] = dados[coluna].astype(str).str.strip()

    if dados["relato"].eq("").any():
        raise ValueError("O FACTO tem relatos vazios.")

    dados.index.name = "id_origem"
    return dados.reset_index()


def marcar_sintomas(relatos: pd.Series) -> pd.DataFrame:
    """Marca, para cada relato, quais sintomas candidatos ele cita."""
    marcas = {}
    for sintoma, padrao in SINTOMAS_CANDIDATOS.items():
        regex = re.compile(padrao, re.IGNORECASE)
        marcas[sintoma] = relatos.map(lambda texto: bool(regex.search(texto)))
    return pd.DataFrame(marcas, index=relatos.index)


def contar_negacoes(relatos: pd.Series) -> int:
    """Conta relatos com alguma negação explícita de sintoma."""
    regexes = [re.compile(padrao, re.IGNORECASE) for padrao in NEGACOES]
    return int(relatos.map(lambda t: any(r.search(t) for r in regexes)).sum())


def sortear_amostra(
    dados: pd.DataFrame,
    por_grupo: int = POR_GRUPO_PADRAO,
    semente: int = SEMENTE_PADRAO,
) -> pd.DataFrame:
    """Sorteia o mesmo número de relatos para cada combinação de rótulo e fonte."""
    tamanhos = dados.groupby(["rotulo_origem", "fonte"]).size()
    pequenos = tamanhos[tamanhos < por_grupo]
    if not pequenos.empty:
        grupo = " / ".join(pequenos.index[0])
        raise ValueError(
            f"O grupo {grupo} tem só {pequenos.iloc[0]} relatos, menos que {por_grupo}."
        )

    amostra = dados.groupby(["rotulo_origem", "fonte"], group_keys=False).sample(
        n=por_grupo, random_state=semente
    )
    return amostra.sort_values(["rotulo_origem", "fonte", "id_origem"]).reset_index(
        drop=True
    )


def calcular_cobertura(dados: pd.DataFrame, marcas: pd.DataFrame) -> pd.DataFrame:
    """Resume, por sintoma, quantos relatos o citam, no geral e por tipo de fonte."""
    reais = dados["fonte"].isin(FONTES_REAIS)
    linhas = []
    for sintoma in marcas.columns:
        citou = marcas[sintoma]
        por_classe = citou.groupby(dados["rotulo_origem"]).mean()
        linhas.append(
            {
                "sintoma": sintoma,
                "relatos_que_citam": int(citou.sum()),
                "pct_total": round(100 * citou.mean(), 1),
                "pct_reais": round(100 * citou[reais].mean(), 1) if reais.any() else None,
                "pct_sinteticos": (
                    round(100 * citou[~reais].mean(), 1) if (~reais).any() else None
                ),
                "classe_mais_associada": por_classe.idxmax(),
                "pct_na_classe": round(100 * por_classe.max(), 1),
            }
        )
    return pd.DataFrame(linhas).sort_values("relatos_que_citam", ascending=False)


def resumir_base(nome: str, dados: pd.DataFrame, marcas: pd.DataFrame) -> pd.DataFrame:
    print(f"\n=== {nome}: {len(dados)} relatos ===")
    print("\n--- Relatos por rótulo de origem e fonte ---")
    print(pd.crosstab(dados["rotulo_origem"], dados["fonte"]).to_string())

    por_relato = marcas.sum(axis=1)
    print("\n--- Sintomas candidatos citados por relato ---")
    print(f"Média: {por_relato.mean():.2f}")
    print(f"Relatos sem nenhum sintoma citado: {int((por_relato == 0).sum())}")
    print(f"Relatos com negação explícita de sintoma: {contar_negacoes(dados['relato'])}")

    cobertura = calcular_cobertura(dados, marcas)
    print("\n--- Cobertura dos sintomas candidatos ---")
    print(cobertura.to_string(index=False))
    cobertura.insert(0, "base", nome)
    return cobertura


def executar(caminho: Path, por_grupo: int, semente: int) -> None:
    facto = carregar_facto(caminho)
    marcas_facto = marcar_sintomas(facto["relato"])

    amostra = sortear_amostra(facto, por_grupo, semente)
    marcas_amostra = marcar_sintomas(amostra["relato"])

    cobertura = pd.concat(
        [
            resumir_base("amostra_piloto", amostra, marcas_amostra),
            resumir_base("facto_completo", facto, marcas_facto),
        ],
        ignore_index=True,
    )

    amostra_salva = amostra.copy()
    amostra_salva["sintomas_auto"] = marcas_amostra.apply(
        lambda linha: "|".join(linha.index[linha]), axis=1
    )
    SAIDA_AMOSTRA.parent.mkdir(parents=True, exist_ok=True)
    amostra_salva.to_csv(SAIDA_AMOSTRA, index=False, encoding="utf-8")
    cobertura.to_csv(SAIDA_COBERTURA, index=False, encoding="utf-8")

    print(f"\nAmostra salva em {SAIDA_AMOSTRA.relative_to(RAIZ)}")
    print(f"Cobertura salva em {SAIDA_COBERTURA.relative_to(RAIZ)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Sorteia a amostra piloto do FACTO e mede a cobertura dos sintomas."
    )
    parser.add_argument(
        "caminho",
        nargs="?",
        default=FACTO_PADRAO,
        type=Path,
        help="FACTO.csv original (padrão: data/raw/FACTO.csv)",
    )
    parser.add_argument("--por-grupo", type=int, default=POR_GRUPO_PADRAO)
    parser.add_argument("--semente", type=int, default=SEMENTE_PADRAO)
    argumentos = parser.parse_args()
    executar(argumentos.caminho, argumentos.por_grupo, argumentos.semente)
