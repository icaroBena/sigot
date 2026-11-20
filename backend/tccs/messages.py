
# ---------------------------------------------------------------
# UC_003 - Manter Proposta de TCC (seção 10)
# ---------------------------------------------------------------

TCC_M01 = (
    'Dados do TCC cadastrados com sucesso! O professor '
    'orientador indicado foi notificado por e-mail.'
)

TCC_M02 = 'As informações do seu TCC foram atualizadas com sucesso.'

TCC_M03 = 'Confirma o cancelamento desta proposta de TCC?'

TCC_M04 = 'Proposta de TCC cancelada com sucesso.'

TCC_M05 = (
    "Erro de validação: Para a modalidade 'Artigo Publicado', é "
    'obrigatório informar as Observações, o Link/URL válido e o '
    'código DOI.'
)

TCC_M06 = (
    'Erro de seleção: O professor coorientador deve ser '
    'diferente do professor orientador principal.'
)

TCC_M07 = (
    'Erro de sincronismo: Os dados deste TCC foram '
    'atualizados em outra sessão. Recarregue a tela e tente '
    'novamente.'
)


# ---------------------------------------------------------------
# UC_004 - Vincular Orientador e Validar Carga Docente (seção 12)
# ---------------------------------------------------------------

VINC_MSG01 = (
    'Orientador vinculado com sucesso! Uma notificação '
    'automática foi enviada por e-mail ao docente.'
)

VINC_MSG02 = (
    'Aviso Informativo: O docente selecionado já atingiu o limite '
    'ideal de {LIMITE} orientandos neste período letivo. O vínculo é '
    'permitido e será registrado com alerta informativo para a '
    'coordenação.'
)

VINC_MSG03 = (
    'Substituição de orientador concluída com sucesso. Os '
    'docentes envolvidos foram notificados por e-mail.'
)

VINC_MSG04 = (
    'Vínculo de orientação registrado com sucesso! O e-mail de '
    'notificação foi agendado na fila de envio.'
)

VINC_MSG05 = (
    'Erro de validação: O docente selecionado encontra-se inativo '
    'para novas orientações no período atual.'
)


# ---------------------------------------------------------------
# Mensagens auxiliares (não constam nos UCs)
# ---------------------------------------------------------------

M_SEM_MATRICULA = (
    'Você precisa estar matriculado em uma turma ativa de TCC '
    'para cadastrar a proposta.'
)

M_TCC_JA_EXISTE = (
    'Você já possui uma proposta de TCC ativa nesta matrícula. '
    'Use "Atualizar Dados do TCC".'
)

M_CLASSIFICACAO_ARTIGO = (
    'Selecione a classificação do artigo: "Artigo a submeter" '
    'ou "Artigo publicado".'
)

M_JA_TEM_ORIENTADOR = (
    'Este TCC já possui orientador ativo. A troca é feita pelo '
    'Professor da Disciplina ("Substituir Orientador").'
)

M_MOTIVO_OBRIGATORIO = 'Informe a justificativa da troca de orientador.'

M_MESMO_ORIENTADOR = 'O novo orientador deve ser diferente do atual.'

M_CANCELAMENTO_BLOQUEADO = (
    'Não é possível cancelar: o trabalho já possui atas '
    'homologadas ou banca agendada.'
)
