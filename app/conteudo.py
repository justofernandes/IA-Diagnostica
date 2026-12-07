"""Textos do aplicativo: nomes, descrições e rótulos em português simples.

O agente aponta a causa provável e não o reparo (ver o escopo em docs/relatorio.md),
então os textos explicam o que cada falha significa, sem instruções de conserto.
"""

NOMES_FALHAS = {
    "falha_armazenamento": "Armazenamento (HD ou SSD)",
    "falha_audio": "Áudio",
    "falha_bateria": "Bateria",
    "falha_placa_mae": "Placa-mãe",
    "falha_placa_video": "Placa de vídeo",
    "falha_ram": "Memória RAM",
    "falha_rede": "Rede e conexão",
    "superaquecimento": "Superaquecimento",
}

DESCRICOES = {
    "falha_armazenamento": (
        "O HD ou o SSD guarda o sistema e os seus arquivos. Quando ele tem defeito ou está "
        "degradado, o computador pode ficar lento, falhar ao salvar ou copiar arquivos e até "
        "não encontrar o sistema ao ligar."
    ),
    "falha_audio": (
        "A saída de som ou o microfone deixam de funcionar por um defeito no hardware de áudio. "
        "Os sinais mais comuns são ficar sem som ou o microfone não ser reconhecido."
    ),
    "falha_bateria": (
        "A bateria do notebook não carrega, descarrega muito rápido ou não sustenta o "
        "equipamento. Em geral o computador só funciona ligado na tomada."
    ),
    "falha_placa_mae": (
        "A placa-mãe liga todas as peças do computador. Quando ela tem defeito, podem aparecer "
        "problemas de energia, o computador pode não ligar ou desligar sozinho, e as portas USB "
        "ou a data e hora podem falhar."
    ),
    "falha_placa_video": (
        "A placa de vídeo cuida da imagem. Quando falha, a imagem pode aparecer com defeitos ou "
        "piscar, e jogos e programas de imagem ficam lentos ou travam."
    ),
    "falha_ram": (
        "A memória RAM guarda os dados dos programas em uso. Quando ela tem defeito ou é "
        "insuficiente, o computador fica lento, trava com frequência e pode mostrar telas azuis."
    ),
    "falha_rede": (
        "O adaptador de rede ou de Wi-Fi não conecta, a conexão cai ou o computador conecta e "
        "mesmo assim fica sem acesso à internet."
    ),
    "superaquecimento": (
        "O processador esquenta demais por causa da ventoinha, do dissipador ou da pasta térmica. "
        "O computador fica lento, a ventoinha faz barulho e ele pode desligar sozinho."
    ),
}

ROTULOS_SINTOMAS = {
    "nao_liga": "Não liga",
    "bipes_ao_ligar": "Bipes ao ligar",
    "desliga_sozinho": "Desliga sozinho",
    "desliga_em_tarefa_pesada": "Desliga em tarefas pesadas",
    "trava_com_frequencia": "Trava com frequência",
    "lento_geral": "Lentidão geral",
    "tela_azul": "Tela azul",
    "aviso_pouca_memoria": "Aviso de pouca memória",
    "esquenta_muito": "Esquenta muito",
    "ventoinha_barulhenta": "Ventoinha barulhenta",
    "erro_ao_salvar": "Erro ao salvar",
    "copia_lenta": "Cópia de arquivos lenta",
    "disco_nao_aparece": "Disco não aparece",
    "imagem_com_defeitos": "Imagem com defeitos",
    "imagem_pisca": "Imagem piscando",
    "jogos_fps_baixo": "Jogos com FPS baixo",
    "bateria_descarrega_rapido": "Bateria descarrega rápido",
    "so_funciona_na_tomada": "Só funciona na tomada",
    "bateria_nao_carrega": "Bateria não carrega",
    "sem_som": "Sem som",
    "microfone_nao_funciona": "Microfone não funciona",
    "wifi_nao_conecta": "Wi-Fi não conecta",
    "conexao_cai": "Conexão cai",
    "conectado_sem_internet": "Conectado sem internet",
    "usb_nao_reconhece": "USB não reconhecido",
    "data_hora_errada": "Data e hora erradas",
    "sistema_nao_carrega": "Sistema não carrega",
}

RESPOSTAS = {"sim": "Sim", "nao": "Não", "nao_sei": "Não sei"}

MOTIVOS_PARADA = {
    "confianca": "Parei porque uma hipótese ficou bem à frente das outras.",
    "limite_perguntas": (
        "Parei porque cheguei ao limite de perguntas. Nenhuma hipótese ficou clara, "
        "então mostro as mais prováveis."
    ),
    "sem_perguntas": "Parei porque já perguntei tudo o que eu sabia.",
}

AVISO = (
    "Este resultado é uma hipótese de um projeto acadêmico e não substitui o laudo de "
    "um técnico. Para confirmar a causa, leve o equipamento a uma assistência."
)


def nome_falha(falha: str) -> str:
    """Nome em português simples; devolve o próprio código se a falha for desconhecida."""
    return NOMES_FALHAS.get(falha, falha.replace("_", " ").capitalize())


def rotulo_sintoma(sintoma: str) -> str:
    return ROTULOS_SINTOMAS.get(sintoma, sintoma.replace("_", " ").capitalize())


def nivel_confianca(probabilidade: float) -> str:
    """Palavra que acompanha o percentual do diagnóstico."""
    if probabilidade >= 0.75:
        return "alta"
    if probabilidade >= 0.5:
        return "moderada"
    return "baixa"


ROTULOS_ESTRATEGIAS = {
    "ganho": "Ganho de informação",
    "aleatoria": "Aleatória (base)",
    "fixa": "Ordem fixa (base)",
}

DESCRICOES_ESTRATEGIAS = {
    "ganho": "Escolhe a pergunta que mais reduz a incerteza sobre a falha, usando as respostas já dadas.",
    "aleatoria": "Sorteia a próxima pergunta entre as que ainda não foram feitas, sem olhar as respostas.",
    "fixa": "Pergunta os sintomas sempre na mesma ordem, como um formulário comum.",
}
