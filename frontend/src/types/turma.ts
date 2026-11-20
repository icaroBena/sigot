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
  ind_nivel_tcc: 'TCC1' | 'TCC2';
  cod_acesso_classroom: string;
  dt_limite_notas: string | null;
  dt_inicio_letivo: string | null; // UC_006 RN01
  dt_fim_letivo: string | null;
  ind_ativo: boolean;
  ts_modificacao: string;
  qtd_matriculados: number;
}

// Corpo do POST /turmas/ e do PUT /turmas/{id}/ (UC_001, FA1 e FA2).
// No PUT, ts_modificacao é obrigatório (RN06).
export interface TurmaPayload {
  ano_letivo: number;
  periodo_letivo: number;
  cod_turma: string;
  id_curso: number;
  id_docente_resp: number;
  ind_nivel_tcc: 'TCC1' | 'TCC2';
  dt_limite_notas?: string | null;
  dt_inicio_letivo?: string | null;
  dt_fim_letivo?: string | null;
  ts_modificacao?: string;
}

// Filtros do Fluxo Principal do UC_001.
export interface FiltrosTurma {
  ano_letivo?: string;
  periodo_letivo?: string;
  id_curso?: string;
  ind_nivel_tcc?: string;
}

// GET /docentes/ (usuarios/serializers.py: DocenteSerializer)
export interface Docente {
  id: number;
  nome: string;
  email: string;
}
