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
  qtd_atas_pendentes: number; // UC_006: atas aguardando o orientador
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
  dados_lattes?: ResumoLattes | Record<string, never>;
  dt_importacao_lattes?: string | null;
}

// UC_005 P4: dados extraídos do XML do Lattes
export interface FormacaoLattes {
  nivel: string;
  curso: string;
  instituicao: string;
  ano_conclusao: number | null;
  concluido: boolean;
}

export interface ArtigoLattes {
  titulo: string;
  ano: number | null;
  doi: string;
  periodico: string;
}

export interface ProjetoLattes {
  nome: string;
  ano_inicio: number | null;
  ano_fim: number | null;
  situacao: string;
}

export interface ResumoLattes {
  id_lattes: string;
  nome: string;
  data_atualizacao: string;
  formacao: FormacaoLattes[];
  palavras_chave: string[];
  artigos: ArtigoLattes[];
  total_artigos: number;
  projetos: ProjetoLattes[];
  total_projetos: number;
}

export interface PreviaLattes {
  extraido: ResumoLattes & { titulacao: string; areas: string[]; linhas_pesquisa: string[] };
  mudancas: {
    titulacao: { atual: string; nova: string; muda: boolean };
    url_lattes: { atual: string; nova: string; muda: boolean };
    areas_novas: string[];
    linhas_novas: string[];
    txt_linhas_pesquisa: string;
    avisos: string[];
  };
}

// UC_005 FA01: painel Match Aluno-Orientador
export type Compatibilidade = 'ALTA' | 'MEDIA' | 'BAIXA' | 'NENHUMA';

export interface Recomendacao {
  id: number;
  nome: string;
  email: string;
  titulacao: string;
  url_lattes: string;
  areas: string[];
  linhas_pesquisa: string;
  qtd_orientandos: number;
  limite: number;
  acima_limite: boolean;
  pontuacao: number;
  compatibilidade: Compatibilidade;
  termos_em_comum: string[];
  lattes_importado: boolean;
}

export interface AlunoSemOrientador {
  id_aluno: number;
  nome_aluno: string;
  curso_origem: string;
  cod_turma: string;
  nivel_tcc: string;
  id_tcc: number | null;
  area_interesse: string;
  sugestoes: Pick<Recomendacao, 'id' | 'nome' | 'pontuacao' | 'compatibilidade' | 'qtd_orientandos' | 'limite' | 'acima_limite'>[];
}

export interface PainelMatch {
  area_utilizada: string;
  tem_tcc: boolean;
  tem_orientador: boolean;
  id_orientador_atual: number | null;
  recomendacoes: Recomendacao[];
  alunos_sem_orientador: AlunoSemOrientador[] | null;
}

export interface PerfilAcademico {
  id: number;
  nome: string;
  email: string;
  titulacao: string;
  url_lattes: string;
  linhas_pesquisa: string;
  areas: string[];
  formacao: FormacaoLattes[];
  artigos: ArtigoLattes[];
  total_artigos: number;
  projetos: ProjetoLattes[];
  total_projetos: number;
  dt_importacao_lattes: string | null;
}
