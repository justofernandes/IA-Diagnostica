"""Paleta e estilos do aplicativo.

Cores da paleta do projeto: turquesa, azul-petróleo, azul-ardósia e âmbar.
As demais são derivadas delas, só para dar contraste de leitura (texto branco sobre turquesa
fica com contraste baixo, então os botões usam uma versão mais escura do turquesa).
"""

TURQUESA = "#2ba5b2"
PETROLEO = "#023e55"
ARDOSIA = "#3b4e73"
AMBAR = "#f7af02"

# Derivadas
TURQUESA_ESCURO = "#17808c"
FUNDO = "#f3f9fa"
BORDA = "#d5e8ec"
TRILHA = "#d5e8ec"
TEXTO_SUAVE = "#4d6577"

FONTE = '"Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif'

CSS = f"""
<style>
:root {{
  --turquesa: {TURQUESA}; --turquesa-escuro: {TURQUESA_ESCURO}; --petroleo: {PETROLEO};
  --ardosia: {ARDOSIA}; --ambar: {AMBAR}; --borda: {BORDA}; --suave: {TEXTO_SUAVE};
}}
html, body, [class*="css"], .stApp {{ font-family: {FONTE}; }}
.stApp {{ background: linear-gradient(180deg, #f3f9fa 0%, #e6f2f4 100%); }}
header[data-testid="stHeader"] {{ background: transparent; }}
footer {{ visibility: hidden; }}
.block-container {{ max-width: 880px; padding-top: 1.6rem; padding-bottom: 3rem; }}
h1, h2, h3 {{ color: var(--petroleo); letter-spacing: -0.01em; }}

/* Cabeçalho */
.marca {{ display: flex; align-items: center; gap: 14px; margin-bottom: 1.2rem; }}
.marca-icone {{ width: 46px; height: 46px; border-radius: 14px; flex: none;
  background: linear-gradient(135deg, var(--turquesa), var(--petroleo));
  display: grid; place-items: center; box-shadow: 0 6px 16px rgba(2,62,85,.22); }}
.marca-titulo {{ font-size: 1.35rem; font-weight: 800; color: var(--petroleo); line-height: 1.1; }}
.marca-sub {{ font-size: .9rem; color: var(--suave); }}

/* Cartões */
.cartao {{ background: #fff; border: 1px solid var(--borda); border-radius: 20px;
  padding: 1.4rem 1.5rem; box-shadow: 0 8px 24px rgba(2,62,85,.07); margin-bottom: 1.1rem; }}
.cartao h3 {{ margin: 0 0 .5rem 0; font-size: 1.05rem; }}
.cartao p {{ margin: 0; color: var(--petroleo); line-height: 1.55; }}
.cartao p.nota {{ color: var(--suave); font-size: .85rem; margin-top: .7rem; }}
.cartao .rotulo + p {{ margin-top: .55rem; }}
.rotulo {{ font-size: .72rem; font-weight: 800; letter-spacing: .09em; text-transform: uppercase;
  color: var(--turquesa-escuro); }}

/* Boas-vindas */
.boas-vindas {{ border-radius: 24px; padding: 2.1rem 2rem; color: #fff; margin-bottom: 1.1rem;
  background: linear-gradient(135deg, var(--turquesa) 0%, var(--petroleo) 100%);
  box-shadow: 0 14px 34px rgba(2,62,85,.25); }}
.boas-vindas h1 {{ color: #fff; font-size: 2rem; line-height: 1.15; margin: 0 0 .6rem 0; }}
.boas-vindas p {{ color: rgba(255,255,255,.92); font-size: 1.05rem; line-height: 1.55; margin: 0; max-width: 40rem; }}
.passos {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 1.1rem; }}
.passo {{ background: #fff; border: 1px solid var(--borda); border-radius: 18px; padding: 1rem 1.1rem; }}
.passo-numero {{ width: 30px; height: 30px; border-radius: 50%; display: grid; place-items: center;
  background: var(--petroleo); color: #fff; font-weight: 800; margin-bottom: .55rem; }}
.passo b {{ display: block; color: var(--petroleo); margin-bottom: .15rem; }}
.passo span {{ color: var(--suave); font-size: .92rem; line-height: 1.45; }}
.etiquetas {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: .6rem; }}
.etiqueta {{ background: #e3f1f3; color: var(--petroleo); border-radius: 999px; padding: .3rem .8rem;
  font-size: .85rem; font-weight: 600; }}

/* Entrevista */
.progresso-topo {{ display: flex; justify-content: space-between; align-items: baseline; margin-bottom: .4rem; }}
.progresso-topo {{ flex-wrap: wrap; gap: 2px 12px; }}
.progresso-topo b {{ color: var(--petroleo); white-space: nowrap; }}
.progresso-topo span {{ color: var(--suave); font-size: .9rem; }}
.progresso-trilha {{ height: 10px; background: var(--borda); border-radius: 999px; overflow: hidden; margin-bottom: 1.2rem; }}
.progresso-barra {{ height: 100%; background: linear-gradient(90deg, var(--turquesa), var(--turquesa-escuro));
  border-radius: 999px; transition: width .4s ease; }}
.pergunta {{ font-size: 1.55rem; font-weight: 800; line-height: 1.3; color: var(--petroleo); margin: .35rem 0 .6rem 0; }}
.ajuda {{ color: var(--suave); font-size: .95rem; }}

/* Botões de resposta */
.stButton > button p {{ font-size: 1.1rem; font-weight: 700; margin: 0; color: inherit; }}
.stButton > button {{ border-radius: 14px; font-weight: 700; font-size: 1.05rem; padding: .7rem 1rem;
  border: 2px solid var(--petroleo); color: var(--petroleo); background: #fff; transition: transform .08s ease, box-shadow .15s ease; }}
.stButton > button:hover {{ transform: translateY(-1px); box-shadow: 0 6px 14px rgba(2,62,85,.18); border-color: var(--petroleo); color: var(--petroleo); }}
.stButton > button:focus-visible {{ outline: 3px solid var(--ambar); outline-offset: 2px; }}
.st-key-btn_sim button {{ background: var(--turquesa-escuro); border-color: var(--turquesa-escuro); color: #fff; }}
.st-key-btn_sim button:hover {{ background: var(--turquesa-escuro); color: #fff; border-color: var(--petroleo); }}
.st-key-btn_nao button {{ background: var(--ardosia); border-color: var(--ardosia); color: #fff; }}
.st-key-btn_nao button:hover {{ background: var(--ardosia); color: #fff; border-color: var(--petroleo); }}
.st-key-btn_iniciar button, .st-key-btn_novo button {{ background: var(--ambar); border-color: var(--ambar); color: var(--petroleo);
  padding: .9rem 2rem; }}
.st-key-btn_iniciar button p, .st-key-btn_novo button p {{ font-size: 1.25rem; }}
.st-key-btn_iniciar button:hover, .st-key-btn_novo button:hover {{ background: #ffc02e; border-color: var(--petroleo); color: var(--petroleo); }}

/* Hipóteses */
.barra-linha {{ margin: .65rem 0; }}
.barra-topo {{ display: flex; justify-content: space-between; font-size: .95rem; margin-bottom: .25rem; color: var(--petroleo); }}
.barra-topo b {{ font-weight: 700; }}
.barra-trilha {{ height: 12px; background: var(--borda); border-radius: 999px; overflow: hidden; }}
.barra-preench {{ height: 100%; border-radius: 999px; background: rgba(59,78,115,.55); transition: width .5s ease; }}
.barra-preench.lider {{ background: linear-gradient(90deg, var(--turquesa), var(--turquesa-escuro)); }}
.nota {{ color: var(--suave); font-size: .85rem; margin-top: .4rem; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: .4rem; }}
.chip {{ border-radius: 999px; padding: .28rem .75rem; font-size: .84rem; font-weight: 600; border: 1px solid var(--borda); background: #fff; color: var(--petroleo); }}
.chip.sim {{ background: var(--turquesa-escuro); border-color: var(--turquesa-escuro); color: #fff; }}
.chip.nao {{ background: var(--ardosia); border-color: var(--ardosia); color: #fff; }}
.chip.nao_sei {{ background: #e3f1f3; border-style: dashed; border-color: var(--ardosia); }}

/* Resultado */
.resultado {{ border-radius: 26px; padding: 2rem 2rem 1.7rem; color: #fff; margin-bottom: 1.1rem;
  background: linear-gradient(135deg, var(--petroleo) 0%, var(--ardosia) 100%);
  box-shadow: 0 16px 38px rgba(2,62,85,.30); border-left: 10px solid var(--ambar); animation: surgir .6s ease both; }}
@keyframes surgir {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
.selo {{ display: inline-block; background: var(--ambar); color: var(--petroleo); font-weight: 800; font-size: .75rem;
  letter-spacing: .1em; text-transform: uppercase; padding: .3rem .8rem; border-radius: 999px; }}
.resultado h2 {{ color: #fff; font-size: 2.5rem; line-height: 1.1; margin: .8rem 0 .4rem 0; }}
.resultado p {{ color: rgba(255,255,255,.92); line-height: 1.55; margin: 0; max-width: 42rem; }}
.medidor {{ display: flex; align-items: center; gap: 14px; margin-top: 1.2rem; }}
.medidor-valor {{ font-size: 2rem; font-weight: 800; color: var(--ambar); min-width: 4.5rem; }}
.medidor-trilha {{ flex: 1; min-width: 7rem; height: 14px; background: rgba(255,255,255,.2); border-radius: 999px; overflow: hidden; }}
.medidor-preench {{ height: 100%; background: var(--ambar); border-radius: 999px; }}
.medidor-texto {{ font-size: .9rem; color: rgba(255,255,255,.88); min-width: 8rem; }}
.aviso-parada {{ background: #fff8e1; border: 1px solid var(--ambar); color: var(--petroleo); border-radius: 14px;
  padding: .8rem 1rem; margin-bottom: 1rem; font-size: .95rem; }}
.aviso-final {{ color: var(--suave); font-size: .85rem; text-align: center; margin-top: 1.2rem; }}
.secao-titulo {{ font-size: 1.2rem; font-weight: 800; color: var(--petroleo); margin: 1.6rem 0 .2rem 0; }}
.secao-sub {{ color: var(--suave); font-size: .92rem; margin-bottom: .6rem; }}

@media (max-width: 640px) {{
  .passos {{ grid-template-columns: 1fr; }}
  .boas-vindas h1 {{ font-size: 1.6rem; }}
  .resultado h2 {{ font-size: 2rem; }}
  .pergunta {{ font-size: 1.3rem; }}
  .medidor {{ flex-wrap: wrap; }}
  .medidor-trilha {{ order: 3; flex-basis: 100%; }}
}}
</style>
"""
