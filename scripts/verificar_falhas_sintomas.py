import csv
import re
import sys
from itertools import combinations
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PERGUNTAS = RAIZ / "data" / "processed" / "perguntas.csv"
MATRIZ = RAIZ / "data" / "processed" / "falha_sintoma_esperado.csv"
PADRAO_NOME = re.compile(r"^[a-z][a-z0-9_]*$")


def ler(caminho):
    with open(caminho, encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        return list(leitor), leitor.fieldnames


def verificar():
    erros = []
    perguntas, _ = ler(PERGUNTAS)
    casos, colunas = ler(MATRIZ)

    sintomas = [linha["sintoma"] for linha in perguntas]
    falhas = [linha["falha"] for linha in casos]
    colunas_sintomas = colunas[1:]

    if not 20 <= len(sintomas) <= 30:
        erros.append(f"São {len(sintomas)} sintomas; o esperado é de 20 a 30.")
    if not 8 <= len(falhas) <= 12:
        erros.append(f"São {len(falhas)} falhas; o esperado é de 8 a 12.")
    for nome in sintomas + falhas:
        if not PADRAO_NOME.match(nome):
            erros.append(f"Nome fora do padrão snake_case: '{nome}'.")
    if len(set(sintomas)) != len(sintomas):
        erros.append("Há sintomas repetidos em perguntas.csv.")
    if len(set(falhas)) != len(falhas):
        erros.append("Há falhas repetidas na matriz.")
    if sintomas != colunas_sintomas:
        erros.append("Os sintomas de perguntas.csv e as colunas da matriz diferem (ou estão em outra ordem).")
    for linha in perguntas:
        if not linha["pergunta"].strip().endswith("?"):
            erros.append(f"A pergunta de '{linha['sintoma']}' não termina com '?'.")

    padroes = {f["falha"]: tuple(f[s] for s in colunas_sintomas) for f in casos}
    for a, b in combinations(padroes, 2):
        if padroes[a] == padroes[b]:
            erros.append(f"'{a}' e '{b}' têm o mesmo padrão de sintomas.")
    for coluna in colunas_sintomas:
        if all(f[coluna] == "0" for f in casos):
            erros.append(f"Nenhuma falha espera o sintoma '{coluna}'.")
    return erros, padroes


if __name__ == "__main__":
    erros, padroes = verificar()
    if erros:
        print("\n".join(erros))
        sys.exit(1)
    menor = min(
        (sum(x != y for x, y in zip(padroes[a], padroes[b])), a, b)
        for a, b in combinations(padroes, 2)
    )
    print(f"OK: {len(padroes)} falhas, nenhum par com o mesmo padrão.")
    print(f"Par mais próximo: {menor[1]} e {menor[2]} (diferem em {menor[0]} sintomas).")
