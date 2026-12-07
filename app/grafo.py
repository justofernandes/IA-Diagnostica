"""Grafo horizontal do caminho percorrido na entrevista.

Cada nó é uma pergunta com a resposta dada. Abaixo dele aparece a hipótese líder depois
dessa resposta. O último nó, em destaque, é a possível causa. A função não depende do
Streamlit, então dá para testar sem abrir o navegador.
"""

from html import escape

from app.conteudo import RESPOSTAS, nome_falha, nivel_confianca, rotulo_sintoma
from app.tema import (
    AMBAR, ARDOSIA, FONTE, PETROLEO, TEXTO_SUAVE, TRILHA, TURQUESA, TURQUESA_ESCURO,
)

LARG_INICIO = 156
LARG_PERGUNTA = 176
LARG_FINAL = 214
ALT_NO = 122
ESPACO = 60
MARGEM = 24
TOPO = 14
ALTURA_SVG = TOPO + ALT_NO + 84
ALTURA_IFRAME = ALTURA_SVG + 78


def quebrar_texto(texto: str, limite: int, max_linhas: int) -> list[str]:
    """Quebra o texto em linhas de até `limite` caracteres, com reticências se passar do máximo."""
    linhas, atual = [], ""
    for palavra in texto.split():
        tentativa = f"{atual} {palavra}".strip()
        if len(tentativa) <= limite or not atual:
            atual = tentativa
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        linhas[-1] = linhas[-1][: max(limite - 1, 1)].rstrip() + "…"
    return linhas


def _texto(x, y, conteudo, tamanho=13, peso=400, cor=PETROLEO, extra=""):
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tamanho}" font-weight="{peso}" '
        f'fill="{cor}" {extra}>{escape(conteudo)}</text>'
    )


def _lider(distribuicao: dict) -> tuple[str, float]:
    falha = max(distribuicao, key=distribuicao.get)
    return falha, distribuicao[falha]


def _abaixo_do_no(x, largura, falha, probabilidade, cor_barra) -> str:
    y = TOPO + ALT_NO
    nome = quebrar_texto(nome_falha(falha), 22, 1)[0]
    barra = largura - 28
    return (
        _texto(x + 14, y + 26, "Líder agora", 10.5, 700, TEXTO_SUAVE, 'letter-spacing=".06em"')
        + _texto(x + 14, y + 44, nome, 13, 700)
        + f'<rect x="{x + 14:.1f}" y="{y + 54}" width="{barra}" height="8" rx="4" fill="{TRILHA}"/>'
        + f'<rect x="{x + 14:.1f}" y="{y + 54}" width="{barra * probabilidade:.1f}" height="8" rx="4" fill="{cor_barra}"/>'
        + _texto(x + 14, y + 80, f"{probabilidade:.0%}", 14, 800)
    )


def _no_inicio(x, historico, rodadas) -> str:
    falha, prob = _lider(rodadas[0]["antes"]) if rodadas else _lider(dict(historico["hipoteses"]))
    corpo = (
        f'<rect x="{x}" y="{TOPO}" width="{LARG_INICIO}" height="{ALT_NO}" rx="18" fill="{PETROLEO}"/>'
        + _texto(x + 16, TOPO + 30, "INÍCIO", 10.5, 800, "#bfe6ea", 'letter-spacing=".1em"')
        + _texto(x + 16, TOPO + 56, "Ponto de partida", 15, 800, "#ffffff")
        + _texto(x + 16, TOPO + 78, "Antes de qualquer", 12, 400, "#d9eef1")
        + _texto(x + 16, TOPO + 94, "resposta sua", 12, 400, "#d9eef1")
    )
    return corpo + _abaixo_do_no(x, LARG_INICIO, falha, prob, TURQUESA)


def _emblema_resposta(x, y, resposta) -> str:
    texto = RESPOSTAS[resposta]
    largura = 22 + 8 * len(texto)
    if resposta == "sim":
        forma = f'fill="{TURQUESA_ESCURO}"'
        cor = "#ffffff"
    elif resposta == "nao":
        forma = f'fill="{ARDOSIA}"'
        cor = "#ffffff"
    else:
        forma = f'fill="#e3f1f3" stroke="{ARDOSIA}" stroke-width="1.4" stroke-dasharray="4 3"'
        cor = PETROLEO
    return (
        f'<rect x="{x}" y="{y}" width="{largura}" height="26" rx="13" {forma}/>'
        + _texto(x + largura / 2, y + 17.5, texto, 12.5, 700, cor, 'text-anchor="middle"')
    )


def _no_pergunta(x, rodada) -> str:
    antes, _ = _lider(rodada["antes"])
    falha, prob = _lider(rodada["depois"])
    mudou = antes != falha
    borda = f'stroke="{AMBAR}" stroke-width="3.5"' if mudou else f'stroke="{ARDOSIA}" stroke-width="1.6"'
    linhas = quebrar_texto(rotulo_sintoma(rodada["sintoma"]), 17, 3)
    titulo = f"Pergunta {rodada['n']}: {rotulo_sintoma(rodada['sintoma'])}. Resposta: {RESPOSTAS[rodada['resposta']]}."
    if mudou:
        titulo += " Esta resposta mudou a hipótese líder."
    corpo = (
        f'<g><title>{escape(titulo)}</title>'
        f'<rect x="{x}" y="{TOPO}" width="{LARG_PERGUNTA}" height="{ALT_NO}" rx="18" fill="#ffffff" {borda}/>'
        + _texto(x + 14, TOPO + 25, f"PERGUNTA {rodada['n']}", 10.5, 800, TURQUESA_ESCURO, 'letter-spacing=".09em"')
    )
    for i, linha in enumerate(linhas):
        corpo += _texto(x + 14, TOPO + 49 + i * 17, linha, 14, 700)
    corpo += _emblema_resposta(x + 14, TOPO + ALT_NO - 38, rodada["resposta"])
    if mudou:
        corpo += f'<circle cx="{x + LARG_PERGUNTA - 18}" cy="{TOPO + 20}" r="7" fill="{AMBAR}"/>'
    corpo += "</g>"
    return corpo + _abaixo_do_no(x, LARG_PERGUNTA, falha, prob, TURQUESA)


def _no_final(x, falha, prob) -> str:
    linhas = quebrar_texto(nome_falha(falha), 15, 2)
    corpo = (
        f'<g><title>Possível causa: {escape(nome_falha(falha))}, {prob:.0%}</title>'
        f'<rect x="{x}" y="{TOPO}" width="{LARG_FINAL}" height="{ALT_NO}" rx="20" fill="{AMBAR}" '
        f'stroke="{PETROLEO}" stroke-width="2.5"/>'
        + _texto(x + 18, TOPO + 28, "POSSÍVEL CAUSA", 10.5, 800, PETROLEO, 'letter-spacing=".1em"')
    )
    for i, linha in enumerate(linhas):
        corpo += _texto(x + 18, TOPO + 56 + i * 24, linha, 21, 800)
    corpo += _texto(x + 18, TOPO + ALT_NO - 16, f"{prob:.0%} · confiança {nivel_confianca(prob)}", 13, 700)
    return corpo + "</g>"


def _seta(x1, x2) -> str:
    y = TOPO + ALT_NO / 2
    return (
        f'<line x1="{x1 + 6}" y1="{y}" x2="{x2 - 12}" y2="{y}" stroke="{ARDOSIA}" stroke-width="2.4" stroke-linecap="round"/>'
        f'<path d="M{x2 - 14} {y - 7} L{x2 - 3} {y} L{x2 - 14} {y + 7} Z" fill="{ARDOSIA}"/>'
    )


def construir_svg(historico: dict) -> str:
    """Desenha o caminho completo, do início até a possível causa."""
    rodadas = historico["rodadas"]
    falha_final, prob_final = historico["hipoteses"][0]

    larguras = [LARG_INICIO] + [LARG_PERGUNTA] * len(rodadas) + [LARG_FINAL]
    posicoes, x = [], MARGEM
    for largura in larguras:
        posicoes.append(x)
        x += largura + ESPACO
    largura_total = x - ESPACO + MARGEM

    partes = [_no_inicio(posicoes[0], historico, rodadas)]
    for posicao, rodada in zip(posicoes[1:-1], rodadas):
        partes.append(_no_pergunta(posicao, rodada))
    partes.append(_no_final(posicoes[-1], falha_final, prob_final))
    for i in range(len(posicoes) - 1):
        partes.append(_seta(posicoes[i] + larguras[i], posicoes[i + 1]))

    resumo = (
        f"Caminho percorrido em {len(rodadas)} pergunta(s), terminando em "
        f"{nome_falha(falha_final)} com {prob_final:.0%}."
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{escape(resumo)}" '
        f'width="{largura_total}" height="{ALTURA_SVG}" viewBox="0 0 {largura_total} {ALTURA_SVG}" '
        f'font-family=\'{FONTE}\'>' + "".join(partes) + "</svg>"
    )


def _legenda() -> str:
    itens = [
        (f"background:{TURQUESA_ESCURO}", "Respondeu Sim"),
        (f"background:{ARDOSIA}", "Respondeu Não"),
        (f"background:#e3f1f3;border:1.5px dashed {ARDOSIA}", "Respondeu Não sei"),
        (f"background:#fff;border:3px solid {AMBAR}", "Esta resposta mudou a hipótese líder"),
    ]
    return "".join(f'<span class="item"><i style="{estilo}"></i>{escape(texto)}</span>' for estilo, texto in itens)


def html_grafo(historico: dict) -> str:
    """Página HTML com a legenda e o grafo, rolável na horizontal e já posicionada no fim."""
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<style>
  html, body {{ margin: 0; background: transparent; font-family: {FONTE}; color: {PETROLEO}; }}
  .legenda {{ display: flex; flex-wrap: wrap; gap: 8px 18px; font-size: 12.5px; padding: 2px 4px 10px; }}
  .item {{ display: inline-flex; align-items: center; gap: 7px; }}
  .item i {{ width: 14px; height: 14px; border-radius: 50%; display: inline-block; box-sizing: border-box; }}
  #trilha {{ overflow-x: auto; overflow-y: hidden; padding-bottom: 8px; }}
  #trilha svg {{ display: block; }}
  .dica {{ font-size: 12px; color: {TEXTO_SUAVE}; padding: 4px; }}
</style></head>
<body>
  <div class="legenda">{_legenda()}</div>
  <div id="trilha">{construir_svg(historico)}</div>
  <div class="dica">Arraste para o lado para ver todas as perguntas.</div>
  <script>
    (function () {{
      var t = document.getElementById('trilha');
      var max = t.scrollWidth - t.clientWidth;
      if (max <= 0) return;
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {{ t.scrollLeft = max; return; }}
      var parar = false;
      ['wheel', 'touchstart', 'mousedown', 'keydown'].forEach(function (nome) {{
        t.addEventListener(nome, function () {{ parar = true; }}, {{ passive: true }});
      }});
      var duracao = Math.min(3500, Math.max(900, max * 1.1)), inicio = null;
      function passo(agora) {{
        if (parar) return;
        if (inicio === null) inicio = agora;
        var p = Math.min(1, (agora - inicio) / duracao);
        var suave = p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2;
        t.scrollLeft = max * suave;
        if (p < 1) requestAnimationFrame(passo);
      }}
      setTimeout(function () {{ requestAnimationFrame(passo); }}, 600);
    }})();
  </script>
</body></html>"""
