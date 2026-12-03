import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CSV_PADRAO = RAIZ / "data" / "processed" / "dataset.csv"

sys.path.append(str(RAIZ))

from src.dados import carregar_csv


def analisar(caminho, minimo_por_classe=15):
    dados = carregar_csv(caminho)
    sintomas = dados.drop(columns="falha")

    total_casos = len(dados)
    total_sintomas = len(sintomas.columns)

    print("\n--- RESUMO ---")
    print(f"Casos: {total_casos}")
    print(f"Sintomas: {total_sintomas}")
    print(f"Classes: {dados['falha'].nunique()}")

    print("\n--- DISTRIBUIÇÃO POR CLASSE ---")
    distribuicao = dados["falha"].value_counts().sort_index()

    for classe, quantidade in distribuicao.items():
        status = "ATENÇÃO" if quantidade < minimo_por_classe else "OK"
        print(f"{classe}: {quantidade} - {status}")

    print("\n--- FREQUÊNCIA DOS SINTOMAS ---")

    total_sim = 0
    total_nao = 0
    total_desconhecido = 0

    for coluna in sintomas.columns:
        sim = int(sintomas[coluna].eq(1).sum())
        nao = int(sintomas[coluna].eq(0).sum())
        desconhecido = int(sintomas[coluna].isna().sum())

        total_sim += sim
        total_nao += nao
        total_desconhecido += desconhecido

        print(f"{coluna}: Sim={sim} | Não={nao} | Desconhecido={desconhecido}")

    total_celulas = total_casos * total_sintomas

    print("\n--- QUALIDADE ---")
    print(f"Sim: {total_sim}")
    print(f"Não: {total_nao}")
    print(f"Desconhecidos: {total_desconhecido}")
    print(f"Percentual desconhecido: {total_desconhecido / total_celulas * 100:.1f}%")

    sem_variacao = [
        coluna for coluna in sintomas if sintomas[coluna].nunique(dropna=True) <= 1
    ]

    totalmente_vazios = [coluna for coluna in sintomas if sintomas[coluna].isna().all()]

    print(f"Sintomas sem variação: {sem_variacao}")
    print(f"Sintomas totalmente vazios: {totalmente_vazios}")

    print("\n--- LIMITAÇÕES ---")
    print("- Campos desconhecidos não significam ausência do sintoma.")
    print("- Existem poucas respostas negativas confirmadas.")
    print("- Alguns sintomas têm poucos registros positivos.")
    print("- Os rótulos herdados do FACTO podem conter ruído.")
    print("- Há casos sintéticos e reais na mesma base.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Análise da distribuição e qualidade do dataset."
    )

    parser.add_argument("caminho", nargs="?", default=CSV_PADRAO)

    parser.add_argument("--minimo-por-classe", type=int, default=15)

    args = parser.parse_args()

    analisar(args.caminho, args.minimo_por_classe)
