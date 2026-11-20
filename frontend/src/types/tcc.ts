// UC_003 / UC_004: campos de tccs/serializers.py (TrabalhoTccSerializer).

export type Modalidade = 'MONOGRAFIA' | 'ARTIGO';
export type SituacaoArtigo = '' | 'A_SUBMETER' | 'PUBLICADO';

export interface DocenteVinculo {
  id: number;
  nome: string;
  email: string;
  titulacao: string;
  url_lattes: string;
  ind_alerta_sobrecarga: boolean;
  dt_vinculacao: string;
}

export interface Tcc {
  id: number;
  id_matricula: number;
  nivel_tcc: 'TCC1' | 'TCC2';
  id_turma: number;
  cod_turma: string;
  ano_letivo: number;
  periodo_letivo: number;
  id_professor_turma: number;
  id_aluno: number;
  nome_aluno: string;
  email_aluno: string;
  curso_origem: string;
  txt_titulo: string;
  txt_subtitulo: string;
  txt_area_interesse: string;
  tp_modalidade: Modalidade;
  st_artigo: SituacaoArtigo;
  txt_obs_artigo: string;
  url_link_artigo: string;
  cod_doi: string;
  txt_resumo: string;
  orientador: DocenteVinculo | null;
  coorientador: DocenteVinculo | null;
  ind_ativo: boolean;
  ts_modificacao: string;
}

// POST /tccs/ e PUT /tccs/{id}/
export interface TccPayload {
  txt_titulo: string;
  txt_subtitulo: string;
  txt_area_interesse: string;
  tp_modalidade: Modalidade;
  st_artigo: SituacaoArtigo;
  txt_obs_artigo: string;
  url_link_artigo: string;
  cod_doi: string;
  txt_resumo: string;
  id_orientador?: number;
  id_coorientador?: number | null;
  ts_modificacao?: string;
}

// GET /tccs/meu/
export interface MatriculaAtual {
  id: number;
  id_turma: number;
  cod_turma: string;
  ano_letivo: number;
  periodo_letivo: number;
  nivel_tcc: 'TCC1' | 'TCC2';
  curso_origem: string;
}

export interface MeuTcc {
  matricula: MatriculaAtual | null;
  tcc: Tcc | null;
}

// Respostas com mensagem do UC e alerta de sobrecarga (UC_004 FA01, MSG02).
export interface RespostaTcc {
  mensagem: string;
  alerta_sobrecarga: string | null;
  tcc: Tcc;
}

export interface RespostaVinculo {
  mensagem: string;
  alerta_sobrecarga: string | null;
}

// GET /docentes/orientadores-ativos/ (UC_004 P2)
export interface OrientadorAtivo {
  id: number;
  nome: string;
  email: string;
  titulacao: string;
  url_lattes: string;
  linhas_pesquisa: string;
  areas: string[];
  qtd_orientandos: number;
  limite: number;
  acima_limite: boolean;
  afinidade: number;
}

// GET/PUT /docentes/perfil/ (UC_005)
export interface PerfilDocente {
  titulacao: string;
  url_lattes: string;
  txt_linhas_pesquisa: string;
  areas: string[];
  dt_atualizacao?: string;
}
