// Campos devolvidos pelo TurmaSerializer do backend (turmas/serializers.py)
export interface Turma {
  id: number;
  ano_letivo: number;
  periodo_letivo: number;
  cod_turma: string;
  id_curso: number;
  curso_nome: string;
  sigla_curso: string;
  id_docente_resp: number;
  nome_docente_resp: string;
  ind_nivel_tcc: string;
  cod_acesso_classroom: string;
  dt_limite_notas: string | null;
  ind_ativo: boolean;
  ts_modificacao: string;
  qtd_matriculados: number;
}