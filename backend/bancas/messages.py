
# ---------------------------------------------------------------
# UC_008 - Agendar Banca Examinadora (seção 12)
# ---------------------------------------------------------------

BANCA_MSG01 = (
    'Banca examinadora agendada com sucesso! Os convites por '
    'e-mail e o evento de calendário (.ics / Google Agenda) foram '
    'enviados aos participantes.'
)

BANCA_MSG02 = (
    'Dados do agendamento da banca atualizados com sucesso. '
    'Os participantes foram notificados.'
)

BANCA_MSG03 = (
    'Agendamento bloqueado (Regra TCC2): A defesa de TCC2 '
    'deve ocorrer com no mínimo 15 dias de antecedência do '
    'encerramento de notas para permitir correções da banca e '
    'emissão da ficha catalográfica na biblioteca.'
)

BANCA_MSG04 = (
    'Conflito de horário: O docente {NOME_DOCENTE} já possui '
    'outra banca examinadora agendada para esta mesma data e '
    'faixa de horário.'
)


# ---------------------------------------------------------------
# UC_009 - Avaliar Defesa e Emitir Documentação (seção 12)
# ---------------------------------------------------------------

BANCA_AVAL_MSG01 = (
    'Banca consolidada com sucesso! A Ata de Avaliação em PDF '
    'foi gerada e as Declarações de Participação foram enviadas '
    'por e-mail aos examinadores.'
)

BANCA_AVAL_MSG02 = (
    'Estudante encaminhado para TCC2 com sucesso! Os dados '
    'do trabalho e a nota obtida ({NOTA}) foram replicados para '
    'a turma subsequente.'
)

BANCA_AVAL_MSG03 = (
    'Atenção: Ainda não é possível consolidar a ata final. '
    'Aguardando a submissão da planilha do examinador: '
    '{NOME_EXAMINADOR}.'
)

BANCA_AVAL_MSG04 = (
    'Valor inválido: A nota atribuída ao critério deve estar '
    'compreendida entre 0,00 e o limite máximo parametrizado.'
)

BANCA_AVAL_MSG05 = (
    'Conexão restabelecida: Suas notas parciais foram '
    'sincronizadas automaticamente com segurança.'
)

# Auxiliares do UC_009
M_PLANILHA_INVALIDA = 'Link de avaliação inválido ou banca cancelada.'
M_JA_SUBMETIDA = 'Sua avaliação já foi submetida e não pode mais ser alterada.'
M_BANCA_ENCERRADA = 'Esta banca já foi encerrada.'
M_JA_CONSOLIDADA = 'Esta banca já foi consolidada.'
M_ANTES_DA_DEFESA = 'A planilha de avaliação fica disponível a partir do dia da defesa ({DATA}).'
M_CRITERIOS_PENDENTES = 'Atribua nota a todos os critérios antes de submeter: {CRITERIOS}.'
M_SOMENTE_PRESIDENTE = 'Apenas o presidente da banca (orientador) pode consolidar a ata.'
M_NAO_E_MEMBRO = 'Você não é membro desta banca.'


# ---------------------------------------------------------------
# Auxiliares (não constam no UC)
# ---------------------------------------------------------------

M_TCC1_APOS_LIMITE = (
    'Agendamento bloqueado (Regra TCC1): a defesa deve ocorrer até '
    'a data final de lançamento de notas da turma ({DATA}).'
)

M_SEM_DT_LIMITE = (
    'A turma não possui data final de lançamento de notas. Informe-a '
    'em Gestão de Turmas antes de agendar a banca.'
)

M_SEM_INSTRUMENTO = (
    'Não existe instrumento de avaliação vigente para {NIVEL} / '
    '{MODALIDADE}. Cadastre-o em "Instrumentos de Avaliação".'
)

M_SEM_ORIENTADOR = 'O trabalho precisa ter orientador vinculado para agendar a banca.'

M_BANCA_JA_AGENDADA = 'Este trabalho já possui uma banca agendada. Use "Reagendar / Editar".'

M_HORARIO_INVALIDO = 'O horário de término deve ser posterior ao horário de início.'

M_DATA_PASSADA = 'A data da defesa não pode estar no passado.'

M_SEM_EXAMINADOR = 'Adicione ao menos um examinador (interno ou externo) à banca.'

M_MEMBRO_INAPTO = (
    'O docente {NOME_DOCENTE} não pode compor a banca: está inativo '
    'ou sem Currículo Lattes cadastrado.'
)

M_ORIENTADOR_COMO_EXAMINADOR = 'O orientador já integra a banca automaticamente.'

M_BANCA_NAO_AGENDADA = 'Somente bancas com status AGENDADA podem ser reagendadas.'

M_SOMENTE_PROFESSOR = (
    'Apenas o Professor da Disciplina responsável pela turma pode '
    'agendar ou alterar esta banca.'
)
