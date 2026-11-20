// UC_006: campos de atas/serializers.py (AtaReuniaoSerializer).

export type StatusAta = 'PENDENTE_VALIDACAO' | 'VALIDADA' | 'DEVOLVIDA_AJUSTE';

export interface Ata {
  id: number;
  id_tcc: number;
  dt_reuniao: string; // AAAA-MM-DD
  txt_pauta_resumo: string;
  txt_proximos_passos: string;
  status_ata: StatusAta;
  txt_obs_devolucao: string;
  ts_registro: string;
  dt_validacao_orientador: string | null;
}

export interface AtaPayload {
  dt_reuniao: string;
  txt_pauta_resumo: string;
  txt_proximos_passos: string;
}

export interface RespostaAta {
  mensagem: string;
  ata: Ata;
}

// GET /turmas/{id}/assiduidade/ (FA02)
export type FaixaAssiduidade = 'REGULAR' | 'ATENCAO' | 'CRITICO';

export interface LinhaAssiduidade {
  id_aluno: number;
  nome_aluno: string;
  email_aluno: string;
  curso_origem: string;
  id_tcc: number | null;
  titulo_tcc: string | null;
  nome_orientador: string | null;
  total_atas: number;
  atas_validadas: number;
  ultima_reuniao: string | null;
  dias_sem_reuniao: number | null;
  faixa: FaixaAssiduidade;
  rotulo_faixa: string;
}

export interface Assiduidade {
  turma: {
    id: number;
    cod_turma: string;
    ano_letivo: number;
    periodo_letivo: number;
    ind_nivel_tcc: string;
  };
  alunos: LinhaAssiduidade[];
}
