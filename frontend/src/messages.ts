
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
