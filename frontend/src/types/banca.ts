// UC_008 / UC_009: campos de bancas/serializers.py.

export type StatusBanca = 'AGENDADA' | 'EM_ANDAMENTO' | 'CONCLUIDA' | 'CANCELADA';
export type PapelBanca = 'ORIENTADOR' | 'EXAMINADOR_INTERNO' | 'EXAMINADOR_EXTERNO';
export type Titulacao = 'ESPECIALISTA' | 'MESTRE' | 'DOUTOR';
export type Resultado = '' | 'APROVADO' | 'APROVADO_COM_RESSALVAS' | 'REPROVADO';

export interface MembroBanca {
  id: number;
  tp_papel_banca: PapelBanca;
  papel: string;
  nome: string;
  email: string;
  titulacao: string;
  instituicao: string;
  id_docente_interno: number | null;
  id_avaliador_externo: number | null;
  vl_nota_individual: string | null;
  ind_submetido: boolean;
  dt_submissao: string | null;
}

export interface Banca {
  id: number;
  id_tcc: number;
  titulo_tcc: string;
  nome_aluno: string;
  nivel_tcc: 'TCC1' | 'TCC2';
  cod_turma: string;
  id_turma: number;
  id_professor_turma: number;
  dt_limite_notas: string | null;
  id_instrumento_aval: number;
  nom_instrumento: string;
  dt_defesa: string; // AAAA-MM-DD
  hr_inicio: string; // HH:MM:SS
  hr_fim: string;
  txt_local_link: string;
  status_banca: StatusBanca;
  vl_media_final: string | null;
  ind_resultado: Resultado;
  resultado: string;
  txt_ressalvas: string;
  dt_consolidacao: string | null;
  membros: MembroBanca[];
  ts_modificacao: string;
  motivo_inelegivel_tcc2: string | null; // null = pode encaminhar (RN03)
  transicao_tcc2: { status: string; ano_periodo_destino: string; vl_nota_reproduzida: string } | null;
  cod_verificacao_ata: string | null;
}

export interface DadosAgenda {
  dt_defesa: string;
  hr_inicio: string;
  hr_fim: string;
  txt_local_link: string;
}

export interface AgendarBancaPayload extends DadosAgenda {
  id_tcc: number;
  ids_docentes: number[];
  ids_externos: number[];
}

export interface AvaliadorExterno {
  id: number;
  nom_completo: string;
  email_externo: string;
  titulacao: Titulacao;
  instituicao_origem: string;
}

export interface RespostaBanca {
  mensagem: string;
  banca: Banca;
}

// UC_009: planilha digital (GET /planilha/{token}/)
export interface CriterioPlanilha {
  id: number;
  nom_criterio: string;
  des_criterio: string;
  vl_peso: string;
  vl_nota_max: string;
  vl_nota: string | null;
}

export interface Planilha {
  banca: { id: number; dt_defesa: string; hr_inicio: string; hr_fim: string; txt_local_link: string; status_banca: StatusBanca };
  trabalho: { aluno: string; titulo: string; subtitulo: string; curso: string; nivel_tcc: string; modalidade: string };
  membro: {
    id: number;
    nome: string;
    papel: string;
    ind_submetido: boolean;
    dt_submissao: string | null;
    txt_parecer_avaliador: string;
    vl_nota_individual: string | null;
  };
  criterios: CriterioPlanilha[];
  nota_parcial: string | null;
  pode_editar: boolean;
}

export interface NotaEnviada {
  id_criterio: number;
  vl_nota: string;
}

export interface VerificacaoDocumento {
  cod_verificacao: string;
  tipo: string;
  dt_emissao: string;
  hash_sha256: string;
  aluno: string;
  titulo: string;
  dt_defesa: string;
  vl_media_final?: string;
  resultado?: string;
  participante?: string;
  papel?: string;
}
