"""Blocos de HTML do aplicativo. Todo texto dinâmico passa por `escape`."""

from html import escape

from app.conteudo import NOMES_FALHAS, RESPOSTAS, nivel_confianca, nome_falha, rotulo_sintoma

ICONE = (
    '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>'
    '<path d="M6 10h3l1.5-3 3 6L15 10h3" stroke="#f7af02"/></svg>'
)


def cabecalho() -> str:
    return (
        f'<div class="marca"><div class="marca-icone">{ICONE}</div><div>'
        '<div class="marca-titulo">Diagnóstico de computador</div>'
        '<div class="marca-sub">Descubra a causa provável de um problema de hardware ou rede</div>'
        "</div></div>"
    )


def boas_vindas() -> str:
    etiquetas = "".join(f'<span class="etiqueta">{escape(nome)}</span>' for nome in NOMES_FALHAS.values())
    passos = [
        ("1", "Responda", "Sim, Não ou Não sei. Não é preciso saber de informática."),
        ("2", "Acompanhe", "Veja as hipóteses mudando a cada resposta que você dá."),
        ("3", "Entenda", "No fim, mostro a causa mais provável e o caminho até ela."),
    ]
    blocos = "".join(
        f'<div class="passo"><div class="passo-numero">{n}</div><b>{escape(t)}</b><span>{escape(d)}</span></div>'
        for n, t, d in passos
    )
    return (
        '<div class="boas-vindas"><h1>O que será que está errado com o seu computador?</h1>'
        "<p>Vou fazer perguntas curtas sobre o que você está vendo. A cada resposta, calculo quais "
        "causas ficam mais prováveis e, no fim, explico como cheguei a elas.</p></div>"
        f'<div class="passos">{blocos}</div>'
        '<div class="cartao"><div class="rotulo">O que eu sei investigar</div>'
        f'<div class="etiquetas">{etiquetas}</div>'
        '<p class="nota">Problemas de programas, de periféricos ou do sistema operacional ficam de fora.</p></div>'
    )


def progresso(numero: int, n_max: int) -> str:
    """Barra de progresso. O limite é um teto: a entrevista pode terminar antes."""
    largura = min(100, round(100 * (numero - 1) / n_max))
    return (
        f'<div class="progresso-topo"><b>Pergunta {numero}</b>'
        f"<span>no máximo {n_max} perguntas, mas costuma acabar antes</span></div>"
        f'<div class="progresso-trilha" role="progressbar" aria-valuemin="0" aria-valuemax="{n_max}" '
        f'aria-valuenow="{numero - 1}"><div class="progresso-barra" style="width:{largura}%"></div></div>'
    )


def barras_hipoteses(hipoteses, limite: int = 3, destacar_primeira: bool = True) -> str:
    """Barras horizontais com as hipóteses mais prováveis. A primeira usa a cor de destaque, se pedido."""
    linhas = []
    for posicao, (falha, probabilidade) in enumerate(hipoteses[:limite]):
        classe = "barra-preench lider" if destacar_primeira and posicao == 0 else "barra-preench"
        linhas.append(
            '<div class="barra-linha"><div class="barra-topo">'
            f"<b>{escape(nome_falha(falha))}</b><span>{probabilidade:.0%}</span></div>"
            f'<div class="barra-trilha"><div class="{classe}" style="width:{probabilidade * 100:.1f}%"></div></div></div>'
        )
    return "".join(linhas)


def chips_respostas(rodadas) -> str:
    """Respostas dadas até agora, uma etiqueta por pergunta, coloridas pela resposta."""
    if not rodadas:
        return ""
    chips = "".join(
        f'<span class="chip {escape(r["resposta"])}">{escape(rotulo_sintoma(r["sintoma"]))}: '
        f'{escape(RESPOSTAS[r["resposta"]])}</span>'
        for r in rodadas
    )
    return f'<div class="chips">{chips}</div>'


def chips_confirmados(rodadas) -> str:
    """Só as perguntas respondidas com Sim, que sustentam a hipótese."""
    confirmados = [r for r in rodadas if r["resposta"] == "sim"]
    if not confirmados:
        return ""
    chips = "".join(f'<span class="chip sim">{escape(rotulo_sintoma(r["sintoma"]))}</span>' for r in confirmados)
    return f'<div class="chips">{chips}</div>'


def cartao_resultado(falha: str, probabilidade: float, descricao: str, conclusivo: bool = True) -> str:
    """Destaque da possível causa, com o percentual e uma explicação em linguagem simples.

    Se a entrevista não chegou a uma hipótese clara, o selo avisa que é só a mais provável.
    """
    selo = "Possível causa" if conclusivo else "Hipótese mais provável"
    medidor = (
        f'<div class="medidor"><div class="medidor-valor">{probabilidade:.0%}</div>'
        f'<div class="medidor-trilha"><div class="medidor-preench" style="width:{probabilidade * 100:.1f}%"></div></div>'
        f'<div class="medidor-texto">confiança {escape(nivel_confianca(probabilidade))}</div></div>'
    )
    return (
        f'<div class="resultado"><span class="selo">{selo}</span>'
        f"<h2>{escape(nome_falha(falha))}</h2><p>{escape(descricao)}</p>{medidor}</div>"
    )


def aviso_parada(texto: str) -> str:
    return f'<div class="aviso-parada">{escape(texto)}</div>'
