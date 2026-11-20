
# ---------------------------------------------------------------
# UC_006 - Gerenciar Atas de Orientação e Assiduidade (seção 12)
# ---------------------------------------------------------------

ATA_MSG01 = (
    'Ata de orientação registrada com sucesso! Um e-mail de '
    'confirmação foi enviado para você e para o seu orientador.'
)

ATA_MSG02 = 'Ata de reunião validada e homologada com sucesso!'

ATA_MSG03 = (
    'Ata devolvida ao estudante para ajustes. Uma notificação foi '
    'enviada por e-mail.'
)

ATA_MSG04 = (
    'Data inválida: Não é permitido registrar atas de reuniões '
    'com data futura.'
)

ATA_MSG05 = (
    'Operação bloqueada: Esta ata já foi formalmente validada '
    'pelo orientador e não pode ser modificada.'
)


# ---------------------------------------------------------------
# Auxiliares (não constam no UC)
# ---------------------------------------------------------------

M_FORA_PERIODO = (
    'Data inválida: a reunião deve estar dentro do período letivo da '
    'turma ({INICIO} a {FIM}).'
)

M_SEM_ORIENTADOR = (
    'É necessário ter um professor orientador vinculado ao TCC '
    'para registrar atas de reunião.'
)

M_PAUTA_CURTA = 'Descreva os pontos tratados na reunião (mínimo de 20 caracteres).'

M_PROXIMOS_PASSOS = 'Informe os próximos passos acordados.'

M_OBS_DEVOLUCAO = 'Informe o que precisa ser ajustado na ata.'

M_ATA_NAO_PENDENTE = 'Somente atas pendentes de validação podem ser validadas ou devolvidas.'

M_SOMENTE_ORIENTADOR = 'Apenas o orientador titular do trabalho pode validar ou devolver atas.'

M_SOMENTE_AUTOR = 'Apenas o aluno autor do TCC pode registrar ou alterar atas.'

# Badges do semáforo (RN03)
FAIXA_REGULAR = 'Regular'
FAIXA_ATENCAO = 'Atenção / Ausente'
FAIXA_CRITICO = 'Alerta de Inatividade / Possível Desistência'
