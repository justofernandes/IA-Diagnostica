"""Detecção dos 27 sintomas de `perguntas.csv` nos relatos do FACTO.

Os relatos estão em inglês, então cada sintoma é procurado por expressões
regulares. Um relato "cita" o sintoma quando casa com todos os padrões de
`todos` e com nenhum de `exceto`. Citar vale como evidência de presença (1);
não citar NÃO é ausência confirmada (ver docs/dicionario_dados.md).

A busca é por palavras, não uma leitura: há falsos positivos e falsos
negativos. Os resultados servem para comparar sintomas e fontes.
"""

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
PERGUNTAS = RAIZ / "data" / "processed" / "perguntas.csv"

FONTES_REAIS = ("survey", "forums")

# Rótulo de origem do FACTO -> falha do projeto (escopo: hardware e rede).
ROTULO_PARA_FALHA = {
    "Memory": "falha_ram",
    "Storage": "falha_armazenamento",
    "CPU/FAN/Heatsink": "superaquecimento",
    "Video Card": "falha_placa_video",
    "Battery": "falha_bateria",
    "Audio": "falha_audio",
    "Network": "falha_rede",
    "Motherboard": "falha_placa_mae",
}


@dataclass(frozen=True)
class Sintoma:
    todos: tuple[str, ...]
    exceto: tuple[str, ...] = ()


# Trechos reaproveitados em mais de um sintoma.
DESLIGA = (
    r"(?<!I )(?<!to )(?<!you )(?<!then )(?<!and )"
    r"(?:turn(?:s|ed|ing)? off|shut(?:s|ting)? ?down|shut(?:s|ting)? off|shutdowns?"
    r"|power(?:s|ed|ing)? off|switch(?:es|ed|ing)? off)"
    r"|\b(?:restarts|reboots)\b|(?:suddenly|randomly|unexpectedly|spontaneously|automatically|keeps?)\s+(?:\w+\s+)?(?:restart|reboot)\w*"
    r"|(?:restart|reboot)\w*\s+(?:itself|by itself|on its own|randomly|suddenly|unexpectedly)|\b(?:is|are)\s+(?:restart|reboot)ing"
)
PESADA = (
    r"\bgam(?:e|es|ing)\b|play(?:ing)? |render\w*|heavy|intensive|demanding|stress"
    r"|under load|high load|video edit|compil\w+|benchmark|photoshop|\b3d\b"
)
LENTO = r"\bslow\w*|sluggish|snail|taking forever|takes? (?:too |very |a )?long|\blag\w*"
CONTEXTO_ARQUIVO = r"cop(?:y|ying|ies)|transfer\w*|\bwrit(?:e|es|ing)\b|\bread(?:ing)?\b|saving files?"
CONTEXTO_REDE = r"internet|network|wi-?fi|wireless|connection|brows\w+|download|upload|\bweb\b|\bsite"
HD = r"(?<!usb )(?<!flash )(?<!pen )(?:hard (?:drive|disk)|hdd|ssd|disk|drive|storage)"
NEGA = r"(?:not|n'?t|never|cannot|unable to|no)"

SINTOMAS: dict[str, Sintoma] = {
    "nao_liga": Sintoma(
        (
            r"no signs? of life|nothing happen\w*|(?:computer|pc|laptop|machine|system|notebook|it) (?:is |was )?(?:completely |totally )?dead|no power"
            r"|(?:won'?t|doesn'?t|does not|will not|can'?t|cannot|not|isn'?t|never)\s+"
            r"(?:\w+\s+)?(?:turn(?:s|ing)? on|power(?:s|ing)? on|powering|boot\w*|start(?:s|ing)?(?: up)?)",
        ),
    ),
    "bipes_ao_ligar": Sintoma((r"\bbeep\w*",)),
    "desliga_sozinho": Sintoma((DESLIGA,), exceto=(PESADA,)),
    "desliga_em_tarefa_pesada": Sintoma((DESLIGA, PESADA)),
    "trava_com_frequencia": Sintoma(
        (r"freez\w*|froze|\bhang(?:s|ing)?\b|lock(?:s|ed|ing)? up|not responding",),
    ),
    "lento_geral": Sintoma((LENTO,), exceto=(CONTEXTO_ARQUIVO, CONTEXTO_REDE, PESADA, r"batter\w+")),
    "tela_azul": Sintoma((r"blue ?screen|\bbsod\b",)),
    "aviso_pouca_memoria": Sintoma(
        (
            r"low (?:on )?memory|out of memory|(?:not enough|insufficient) (?:memory|ram)"
            r"|(?:memory|ram)\b.{0,30}\bfull|memory (?:warning|leak)|(?:high|full) (?:memory|ram)",
        ),
    ),
    "esquenta_muito": Sintoma(
        (r"overheat\w*|too hot|\bhot\b|high temp\w*|heating|\bheats\b|\bwarm\b|thermal",),
    ),
    "ventoinha_barulhenta": Sintoma(
        (
            r"\b(?:fans?|coolers?)\b.{0,50}(?:loud|noise|noisy|spinning|whirr?\w*|buzz\w*|rattl\w*|sound)"
            r"|(?:loud|noise|noisy|whirr?\w*|buzz\w*|rattl\w*).{0,50}\b(?:fans?|coolers?)\b",
        ),
    ),
    "erro_ao_salvar": Sintoma(
        (
            r"(?:error|fail\w*|cannot|can'?t|unable|won'?t|corrupt\w*).{0,40}\b(?:sav(?:e|ing)|writ(?:e|ing))\b"
            r"|\b(?:sav(?:e|ing)|writ(?:e|ing))\b.{0,30}(?:error|fail\w*|corrupt\w*)"
            r"|read-?only|files? (?:are |is |got )?(?:corrupt\w*|missing|lost)",
        ),
    ),
    "copia_lenta": Sintoma(
        (
            rf"(?:{CONTEXTO_ARQUIVO}).{{0,50}}(?:{LENTO})|(?:{LENTO}).{{0,50}}(?:{CONTEXTO_ARQUIVO})",
        ),
        exceto=(r"\bgam(?:e|es|ing)\b",),
    ),
    "disco_nao_aparece": Sintoma(
        (
            rf"{HD}.{{0,50}}(?:not (?:be )?(?:detect\w*|recogni[sz]\w*|show\w*|appear\w*|found|visible|listed)"
            r"|n'?t (?:detect|recogni|show|appear|see|found)|missing|disappear\w*)"
            rf"|(?:{NEGA}\s+(?:detect\w*|recogni[sz]\w*|find|see|show))\s.{{0,30}}{HD}"
            r"|no boot(?:able)? (?:device|disk|drive)|boot device (?:not found|missing)",
        ),
    ),
    "imagem_com_defeitos": Sintoma(
        (
            r"artifact\w*|distort\w*|glitch\w*|lines on|stripes?|garbled|pixelat\w*|tearing|wavy|discolou?r\w*"
            r"|dead pixels?|colou?rs? (?:are |is )?(?:wrong|off|weird|strange)|corrupted (?:image|display|screen|video)",
        ),
    ),
    "imagem_pisca": Sintoma(
        (
            r"flicker\w*"
            r"|(?:screen|image|display|monitor|video)\W+(?:\w+\W+){0,4}(?:blink\w*\b(?! cursor)|flash\w*|turns? off and on)"
            r"|(?:blink\w*|flash\w*) (?:screen|image|display)",
        ),
    ),
    "jogos_fps_baixo": Sintoma(
        (
            r"\bfps\b|frame ?rate|frames per second|stutter\w*"
            r"|\bgam(?:e|es|ing)\b.{0,60}(?:\bslow\w*|\blag\w*|choppy)"
            r"|(?:\bslow\w*|\blag\w*|choppy).{0,60}\bgam(?:e|es|ing)\b",
        ),
    ),
    "bateria_descarrega_rapido": Sintoma(
        (
            r"discharg\w*.{0,20}(?:fast|quick\w*|rapid\w*|too)|(?:fast|quick\w*|rapid\w*|too).{0,20}discharg\w*"
            r"|battery.{0,30}drain\w*|drain\w*.{0,20}battery|battery life|low on battery|dies (?:quickly|fast)"
            r"|(?:not|n'?t|won'?t|no)\s+hold\w*\s+(?:a\s+)?charge|runs? out|lasts? (?:only|just|very|so)"
            r"|(?:loses|losing) (?:charge|battery)",
        ),
    ),
    "so_funciona_na_tomada": Sintoma(
        (
            r"(?:only|just) (?:work\w*|runs?|stays?|on).{0,40}(?:plugged|charger|power|outlet|socket|cable|wall|\bac\b)"
            r"|(?:unplug\w*|without (?:the )?(?:charger|power|\bac\b)).{0,40}(?:off|dies?|shut\w*)"
            r"|(?:off|dies?|shut\w*).{0,40}unplug\w*",
        ),
    ),
    "bateria_nao_carrega": Sintoma(
        (
            rf"{NEGA}\s+(?:\w+\s+){{0,2}}charg(?:e|es|ing)\b|cannot be fully charged|stuck at \d+ ?%"
            r"|battery.{0,40}(?:doesn'?t|does not|never|barely|won'?t|not) (?:go|goes|going|rise|increase|charge)",
        ),
        exceto=(r"(?:not|n'?t|won'?t|no)\s+hold\w*\s+(?:a\s+)?charge",),
    ),
    "sem_som": Sintoma(
        (
            r"no sound|no audio|can'?t hear(?! me)|cannot hear(?! me)|can not hear(?! me)|hear nothing"
            r"|not playing audio|sound (?:is )?(?:not working|gone)|sound (?:\w+ )?(?:stopped|disappeared)",
        ),
    ),
    "microfone_nao_funciona": Sintoma(
        (r"micro?phone|\bmic\b|(?:can'?t|cannot|can not|couldn'?t|don'?t|doesn'?t) hear me",),
    ),
    "wifi_nao_conecta": Sintoma(
        (
            rf"\b(?:wi-?fi|wireless|wlan)\b.{{0,50}}\b{NEGA}\s+(?:\w+\s+){{0,2}}(?:connect\w*|detect\w*|find\w*|found|recogni[sz]\w*|see|show\w*|work\w*|appear\w*|available)"
            rf"|\b{NEGA}\s+(?:\w+\s+){{0,2}}(?:connect\w*|detect\w*|find\w*|recogni[sz]\w*|see|work\w*)\b.{{0,40}}\b(?:wi-?fi|wireless|wlan)\b"
            r"|(?:can'?t|cannot|unable to|won'?t|not)\s+(?:\w+\s+)?connect(?:ing)? to (?:the |my |any )?(?:network|router)",
        ),
    ),
    "conexao_cai": Sintoma(
        (
            r"(?:wi-?fi|wireless|network|internet|connection|router|ethernet|\blan\b|online|signal)"
            r".{0,50}(?:disconnect\w*|\bdrop\w*|intermittent|unstable|\blost\b|losing|cuts? out)"
            r"|(?:disconnect\w*|\bdrop\w*|intermittent|unstable|losing|cuts? out).{0,50}"
            r"(?:wi-?fi|wireless|network|internet|connection|router|ethernet|\blan\b|online|signal)",
        ),
    ),
    "conectado_sem_internet": Sintoma(
        (
            r"no internet|internet (?:access |connection )?(?:is )?(?:not working|down|unavailable|n'?t working)|internet (?:access )?(?:is )?(?:not|n'?t) "
            r"|without (?:an )?internet|connected\b.{0,60}\b(?:but|yet|however)\b.{0,60}\b(?:no|not|can'?t|cannot|without)\b.{0,30}(?:internet|\bweb\b|sites?|pages?|access)"
            r"|(?:can'?t|cannot|unable to) (?:access|browse|open|load).{0,20}(?:internet|\bweb\b|sites?|pages?)",
        ),
    ),
    "usb_nao_reconhece": Sintoma(
        (
            r"\busb\b"
            r"|(?:keyboards?|mouse|mice|peripherals?|plug and play|external (?:drive|device)s?|devices?)"
            r".{0,40}(?:not|n'?t|never) (?:recogni[sz]\w*|detect\w*|work\w*|found|read\w*|show\w*)"
            r"|(?:not|n'?t) (?:recogni[sz]\w*|detect\w*|read\w*).{0,20}(?:keyboards?|mouse|mice|devices?|peripherals?|plug)",
        ),
    ),
    "data_hora_errada": Sintoma(
        (
            r"\bclock\b|\bcmos\b|bios (?:battery|clock|date|time)|date (?:and|&|/) ?time"
            r"|\bdate\b.{0,30}(?:wrong|incorrect|reset\w*)|(?:wrong|incorrect|reset\w*).{0,30}\bdate\b"
            r"|(?:wrong|incorrect|resetting|resets?)\W+(?:\w+\W+){0,2}time\b|\btime\b\W+(?:\w+\W+){0,2}(?:is wrong|incorrect|resets?|resetting)",
        ),
    ),
    "sistema_nao_carrega": Sintoma(
        (
            r"stuck (?:on|at|in) (?:the )?(?:logo|loading|boot|startup|welcome|windows)|boot ?loops?"
            r"|(?:no|missing|invalid|not found).{0,20}operating system|operating system (?:not found|missing)"
            r"|no bootable|inaccessible boot|blinking cursor"
            r"|windows (?:won'?t|doesn'?t|does not|can'?t|fails? to|not|never) (?:\w+ )?(?:load|start|boot|open)"
            r"|(?:won'?t|doesn'?t|not|never)\s+(?:\w+\s+)?(?:load|get past).{0,20}(?:windows|\bos\b|operating system|logo|loading screen)",
        ),
    ),
}

_COMPILADOS = {
    nome: (
        [re.compile(p, re.IGNORECASE) for p in sintoma.todos],
        [re.compile(p, re.IGNORECASE) for p in sintoma.exceto],
    )
    for nome, sintoma in SINTOMAS.items()
}


def ler_nomes_dos_sintomas(caminho: str | Path = PERGUNTAS) -> list[str]:
    """Lê os nomes dos sintomas (coluna `sintoma`) de perguntas.csv, na ordem do arquivo."""
    return pd.read_csv(caminho, encoding="utf-8")["sintoma"].tolist()


def cita_sintoma(texto: str, sintoma: str) -> bool:
    todos, exceto = _COMPILADOS[sintoma]
    return all(r.search(texto) for r in todos) and not any(r.search(texto) for r in exceto)


def marcar_sintomas(relatos: pd.Series, sintomas: list[str] | None = None) -> pd.DataFrame:
    """Marca (True/False), para cada relato, quais sintomas ele cita.

    As colunas seguem a ordem de `perguntas.csv`, que é a ordem da base de treino.
    """
    nomes = sintomas if sintomas is not None else ler_nomes_dos_sintomas()
    desconhecidos = set(nomes) - set(SINTOMAS)
    if desconhecidos:
        raise ValueError(f"Sintomas sem padrão de busca: {', '.join(sorted(desconhecidos))}.")
    return pd.DataFrame(
        {nome: relatos.map(lambda t, n=nome: cita_sintoma(t, n)) for nome in nomes},
        index=relatos.index,
    )
