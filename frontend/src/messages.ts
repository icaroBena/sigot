
// Textos exatos dos UCs (docs/UC_*.pdf). O backend é a fonte principal;
// estes são usados na validação local e nas confirmações da tela.
export const MSG = {
  // UC_001 - Manter Turmas de TCC (seção 10)
  turma: {
    M01:
      'Turma cadastrada com sucesso! O código de acesso para auto-inscrição dos alunos foi gerado.',
    M02:
      'Os dados da turma foram atualizados com sucesso.',
    M03:
      'Deseja realmente inativar esta turma? O código de auto-inscrição será revogado para novos estudantes.',
    M04:
      'Turma inativada com sucesso.',
    M05:
      'Falha no cadastro: Já existe uma turma registrada com este código para o ano e período letivo informados.',
    M06:
      'Operação bloqueada: Não é permitido alterar o nível (TCC1/TCC2) de uma turma que já possui estudantes matriculados.',
    M07:
      'Inativação não permitida: Esta turma possui atas de orientação ou bancas examinadoras vinculadas.',
    M08:
      'Erro de sincronismo: Os dados desta turma foram modificados em outra sessão. A tela foi atualizada com as informações mais recentes.',
  },

  // UC_003 - Manter Proposta de TCC (seção 10)
  tcc: {
    M01:
      'Dados do TCC cadastrados com sucesso! O professor orientador indicado foi notificado por e-mail.',
    M02:
      'As informações do seu TCC foram atualizadas com sucesso.',
    M03:
      'Confirma o cancelamento desta proposta de TCC?',
    M04:
      'Proposta de TCC cancelada com sucesso.',
    M05:
      "Erro de validação: Para a modalidade 'Artigo Publicado', é obrigatório informar as Observações, o Link/URL válido e o código DOI.",
    M06:
      'Erro de seleção: O professor coorientador deve ser diferente do professor orientador principal.',
    M07:
      'Erro de sincronismo: Os dados deste TCC foram atualizados em outra sessão. Recarregue a tela e tente novamente.',
  },

  // UC_004 - Vincular Orientador e Validar Carga Docente (seção 12)
  vinculo: {
    // {LIMITE} vem de tb_parametro_sistema (LIMITE_IDEAL_ORIENTANDOS)
    MSG02: (limite: number) =>
      `Aviso Informativo: O docente selecionado já atingiu o limite ideal de ${limite} orientandos neste período letivo. O vínculo é permitido e será registrado com alerta informativo para a coordenação.`,
    acimaDoLimite: 'Acima do limite ideal - Permitido com alerta',
  },

  // UC_005 - Perfil docente (seção 12)
  perfil: {
    MSG01: 'Perfil docente e áreas de interesse atualizados com sucesso!',
    MSG03:
      'Atenção: Informe ao menos uma área de interesse ou linha de pesquisa para salvar o perfil de orientação.',
  },

  // UC_006 - Atas de Orientação e Assiduidade (seção 12)
  ata: {
    MSG01:
      'Ata de orientação registrada com sucesso! Um e-mail de confirmação foi enviado para você e para o seu orientador.',
    MSG02: 'Ata de reunião validada e homologada com sucesso!',
    MSG03: 'Ata devolvida ao estudante para ajustes. Uma notificação foi enviada por e-mail.',
    MSG04: 'Data inválida: Não é permitido registrar atas de reuniões com data futura.',
    MSG05:
      'Operação bloqueada: Esta ata já foi formalmente validada pelo orientador e não pode ser modificada.',
  },

  // UC_007 - Manter Critérios de Avaliação (seção 10)
  instrumento: {
    M01: 'Instrumento e critérios de avaliação cadastrados com sucesso!',
    M02: 'Planilha de critérios atualizada com sucesso para as próximas bancas.',
    M03: 'Confirma a inativação deste instrumento de avaliação?',
    M04: 'Instrumento de avaliação inativado com sucesso.',
    M05:
      'Erro de validação matemática: A soma das pontuações/pesos dos critérios deve totalizar exatamente 10,00 pontos (ou 100%).',
    M06: 'Atenção: Adicione ao menos um critério avaliativo antes de salvar o instrumento.',
    M07: 'Erro de concorrência: Este instrumento foi modificado em outra sessão. A tela foi recarregada.',
  },

  // UC_008 - Agendar Banca Examinadora (seção 12)
  banca: {
    MSG01:
      'Banca examinadora agendada com sucesso! Os convites por e-mail e o evento de calendário (.ics / Google Agenda) foram enviados aos participantes.',
    MSG02: 'Dados do agendamento da banca atualizados com sucesso. Os participantes foram notificados.',
    MSG03:
      'Agendamento bloqueado (Regra TCC2): A defesa de TCC2 deve ocorrer com no mínimo 15 dias de antecedência do encerramento de notas para permitir correções da banca e emissão da ficha catalográfica na biblioteca.',
  },

  // UC_009 - Avaliar Defesa e Emitir Documentação (seção 12)
  defesa: {
    MSG04: 'Valor inválido: A nota atribuída ao critério deve estar compreendida entre 0,00 e o limite máximo parametrizado.',
    MSG05: 'Conexão restabelecida: Suas notas parciais foram sincronizadas automaticamente com segurança.',
  },

  // UC_002 - Gerenciar Matrículas e Auto-inscrição
  matricula: {
    codigoInvalido:
      'Código de acesso inválido ou pertencente a uma turma inativa. Verifique o código junto ao professor da disciplina.',

    inscricaoSucesso:
      'Inscrição realizada com sucesso!',

    inclusaoSucesso:
      'Estudante incluído diretamente na turma com sucesso.',

    remocaoSucesso:
      'Estudante removido da turma. Uma notificação automática com a justificativa foi enviada ao e-mail do aluno.',

    justificativaObrigatoria:
      'Atenção: É obrigatório informar uma justificativa detalhada (mínimo de 10 caracteres) para remover o estudante da turma.',

    buscaAluno:
      'Digite o nome, e-mail ou matrícula do aluno.',

    nenhumAluno:
      'Nenhum aluno encontrado.',

    nenhumaMatricula:
      'Você ainda não está inscrito em nenhuma turma.',
  },
};
