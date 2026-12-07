from copy import deepcopy
from random import choice
from typing import Literal

import numpy as np
from sklearn.naive_bayes import BernoulliNB

# Padrões escolhidos na validação cruzada da base ampla (docs/avaliacao_entrevistas.md).
TAU_PADRAO = 0.5
DELTA_PADRAO = 0.1
N_MAX_PADRAO = 20

# Como o agente escolhe a próxima pergunta:
# - ganho: a de maior ganho de informação esperado (o agente do projeto);
# - aleatoria: sorteia entre as que ainda não foram feitas (linha de base);
# - fixa: segue a ordem das colunas do CSV, sem olhar as respostas (linha de base).
ESTRATEGIAS = ("ganho", "aleatoria", "fixa")
ESTRATEGIA_PADRAO = "ganho"


def probabilidades(modelo: BernoulliNB, respostas: dict[str, int | None]) -> np.ndarray:
    """Calcula as probabilidades das falhas na ordem de modelo.classes_.

    Cada resposta é 1 (sim), 0 (não) ou None (não sei). Sintomas que ainda
    não foram perguntados podem ficar fora do dicionário.
    """
    colunas = modelo.feature_names_in_
    desconhecidos = respostas.keys() - set(colunas)
    if desconhecidos:
        sintoma = min(desconhecidos)
        raise ValueError(f"Sintoma desconhecido pelo modelo: '{sintoma}'.")

    pontuacoes = modelo.class_log_prior_.copy()
    for indice, sintoma in enumerate(colunas):
        resposta = respostas.get(sintoma)
        if resposta is None:
            continue
        if resposta not in (0, 1):
            raise ValueError(f"A resposta para '{sintoma}' deve ser 0, 1 ou None.")

        log_presenca = modelo.feature_log_prob_[:, indice]
        if resposta == 1:
            pontuacoes += log_presenca
        else:
            # log(1 - P(presença | falha)), inclusive se a ausência for impossível.
            with np.errstate(divide="ignore"):
                pontuacoes += np.log(-np.expm1(log_presenca))

    maior = pontuacoes.max()
    if np.isneginf(maior):
        raise ValueError("As respostas têm probabilidade zero para todas as falhas.")

    # Subtrair a maior pontuação evita valores minúsculos ao voltar do log.
    pesos = np.exp(pontuacoes - maior)
    return pesos / pesos.sum()


def calcular_ranking(
    modelo: BernoulliNB, respostas: dict[str, int | None]
) -> list[tuple[str, float]]:
    """Ordena as falhas da mais provável para a menos provável."""
    chances = probabilidades(modelo, respostas)
    ranking = [(str(falha), float(p)) for falha, p in zip(modelo.classes_, chances)]
    return sorted(ranking, key=lambda item: item[1], reverse=True)


def _entropia(chances: np.ndarray) -> float:
    """Mede a incerteza em bits. Hipóteses com probabilidade zero não contribuem."""
    positivas = chances[chances > 0]
    return float(-np.sum(positivas * np.log2(positivas)))


def escolher_proxima_pergunta(
    modelo: BernoulliNB, respostas: dict[str, int | None]
) -> tuple[str | None, dict[str, float]]:
    """Devolve o sintoma de maior ganho de informação e os ganhos em bits.

    Exclui sintomas já perguntados, inclusive os respondidos com None.
    Em caso de empate, usa a ordem das colunas do modelo.
    """
    chances_atuais = probabilidades(modelo, respostas)
    entropia_atual = _entropia(chances_atuais)
    ganhos = {}

    for indice, sintoma in enumerate(modelo.feature_names_in_):
        if sintoma in respostas:
            continue

        log_presenca = modelo.feature_log_prob_[:, indice]
        entropia_esperada = 0.0
        for chances_resposta_por_falha in (
            np.exp(log_presenca),
            -np.expm1(log_presenca),
        ):
            # Cada peso é a chance conjunta da falha e da resposta simulada.
            pesos = chances_atuais * chances_resposta_por_falha
            chance_resposta = float(pesos.sum())
            if chance_resposta > 0:
                entropia_esperada += chance_resposta * _entropia(
                    pesos / chance_resposta
                )

        # Corrige resíduos negativos causados por arredondamento.
        ganhos[str(sintoma)] = max(0.0, entropia_atual - entropia_esperada)

    pergunta = max(ganhos, key=ganhos.__getitem__, default=None)
    return pergunta, ganhos


class Entrevista:
    """Conduz uma sessão de diagnóstico com um modelo já treinado."""

    def __init__(
        self,
        modelo: BernoulliNB,
        tau: float = TAU_PADRAO,
        delta: float = DELTA_PADRAO,
        n_max: int = N_MAX_PADRAO,
        *,
        sortear_primeira: bool = False,
        estrategia: str = ESTRATEGIA_PADRAO,
    ) -> None:
        if not 0 <= tau <= 1 or not 0 <= delta <= 1:
            raise ValueError("tau e delta precisam estar entre 0 e 1.")
        if estrategia not in ESTRATEGIAS:
            raise ValueError(f"A estratégia deve ser uma de: {', '.join(ESTRATEGIAS)}.")
        if type(n_max) is not int or n_max < 1:
            raise ValueError("n_max precisa ser um inteiro maior ou igual a 1.")

        self._modelo = modelo
        self._tau = float(tau)
        self._delta = float(delta)
        self._n_max = n_max
        self._sortear_primeira = sortear_primeira
        self._estrategia = estrategia
        self._respostas: dict[str, int | None] = {}
        self._rodadas: list[dict] = []
        self._pendente: tuple[str, dict[str, float]] | None = None
        self._hipoteses = calcular_ranking(modelo, self._respostas)
        self._parada = None if len(modelo.feature_names_in_) else "sem_perguntas"

    def proxima_pergunta(self) -> str | None:
        """Devolve a pergunta pendente ou escolhe a próxima pelo maior ganho."""
        if self.terminou():
            return None
        if self._pendente is None:
            pergunta, ganhos = escolher_proxima_pergunta(self._modelo, self._respostas)
            if pergunta is None:
                self._parada = "sem_perguntas"
                return None
            # Os ganhos são sempre calculados, para o painel comparar o que cada estratégia perderia.
            if self._estrategia == "aleatoria":
                pergunta = choice(list(ganhos))
            elif self._estrategia == "fixa":
                pergunta = next(iter(ganhos))
            elif self._sortear_primeira and not self._rodadas:
                pergunta = choice(list(ganhos))
            self._pendente = pergunta, ganhos
        return self._pendente[0]

    def responder(self, resposta: Literal["sim", "nao", "nao_sei"]) -> None:
        """Registra a resposta à pergunta pendente e verifica a parada."""
        if self._pendente is None:
            raise ValueError("Solicite uma pergunta antes de responder.")
        valores = {"sim": 1, "nao": 0, "nao_sei": None}
        if resposta not in valores:
            raise ValueError("A resposta deve ser 'sim', 'nao' ou 'nao_sei'.")

        pergunta, ganhos = self._pendente
        respostas = {**self._respostas, pergunta: valores[resposta]}
        hipoteses = calcular_ranking(self._modelo, respostas)
        self._rodadas.append(
            {
                "n": len(self._rodadas) + 1,
                "sintoma": pergunta,
                "ganhos": ganhos,
                "resposta": resposta,
                "antes": dict(self._hipoteses),
                "depois": dict(hipoteses),
            }
        )
        self._respostas = respostas
        self._hipoteses = hipoteses
        self._pendente = None

        lider = hipoteses[0][1]
        segunda = hipoteses[1][1] if len(hipoteses) > 1 else 0.0
        if lider >= self._tau and lider - segunda >= self._delta:
            self._parada = "confianca"
        elif len(self._rodadas) >= self._n_max:
            self._parada = "limite_perguntas"
        elif len(respostas) == len(self._modelo.feature_names_in_):
            self._parada = "sem_perguntas"

    def terminou(self) -> bool:
        """Indica se alguma regra encerrou a entrevista."""
        return self._parada is not None

    def resultado(self) -> list[tuple[str, float]] | None:
        """Devolve as hipóteses a exibir quando a entrevista terminar."""
        if not self.terminou():
            return None
        limite = 1 if self._parada == "confianca" else 3
        return self._hipoteses[:limite]

    def historico(self) -> dict:
        """Devolve uma cópia da sessão no formato JSON documentado."""
        parametros = {"tau": self._tau, "delta": self._delta, "n_max": self._n_max}
        if self._sortear_primeira:
            parametros["sortear_primeira"] = True
        if self._estrategia != ESTRATEGIA_PADRAO:
            parametros["estrategia"] = self._estrategia
        return {
            "versao": 1,
            "parametros": parametros,
            "rodadas": deepcopy(self._rodadas),
            "parada": self._parada,
            "hipoteses": [[falha, chance] for falha, chance in self._hipoteses],
        }
