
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
