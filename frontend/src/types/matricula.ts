
export interface Matricula {
  id: number;
  id_aluno: number;
  nome_aluno: string;
  email_aluno: string;
  matricula_aluno: string;
  sigla_curso_origem: string;
  curso_diferente: boolean;
  tp_ingresso: 'CODIGO_ACESSO' | 'INCLUSAO_DIRETA';
  dt_matricula: string;
}

export interface MinhaMatricula {
  id: number;
  id_turma: number;
  cod_turma: string;
  ano_letivo: number;
  periodo_letivo: number;
  ind_nivel_tcc: 'TCC1' | 'TCC2';
  sigla_curso_turma: string;
  dt_matricula: string;
}

export interface AlunoBusca {
  id: number;
  nome: string;
  email: string;
  matricula: string;
  curso_origem: string | null;
}
