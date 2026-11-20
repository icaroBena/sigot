// UC_007: campos de avaliacao/serializers.py.

export type NivelInstrumento = 'TCC1' | 'TCC2' | 'AMBOS';
export type ModalidadeInstrumento = 'MONOGRAFIA' | 'ARTIGO' | 'AMBAS';

// Decimais chegam como string ("3.00") para não perder precisão.
export interface Criterio {
  id?: number;
  nom_criterio: string;
  des_criterio: string;
  vl_peso: string;
  vl_nota_max: string;
  nr_ordem?: number;
}

export interface Instrumento {
  id: number;
  nom_instrumento: string;
  ind_nivel_tcc: NivelInstrumento;
  tp_modalidade: ModalidadeInstrumento;
  ind_vigente: boolean;
  nr_versao: number;
  id_instrumento_origem: number | null;
  ind_ativo: boolean;
  ts_modificacao: string;
  criterios: Criterio[];
  soma_pesos: string;
  soma_notas: string;
}

export interface InstrumentoPayload {
  nom_instrumento: string;
  ind_nivel_tcc: NivelInstrumento;
  tp_modalidade: ModalidadeInstrumento;
  ind_vigente: boolean;
  criterios: Criterio[];
  ts_modificacao?: string;
}

export interface RespostaInstrumento {
  mensagem: string;
  nova_versao?: boolean;
  instrumento: Instrumento;
}
