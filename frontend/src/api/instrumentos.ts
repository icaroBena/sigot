import { api } from './client';

import type { Instrumento, InstrumentoPayload, RespostaInstrumento } from '../types/instrumento';

// UC_007 - Manter Critérios de Avaliação
export const instrumentosApi = {
  listar: () => api.get<Instrumento[]>('/instrumentos/').then((r) => r.data),

  obter: (id: number) => api.get<Instrumento>(`/instrumentos/${id}/`).then((r) => r.data),

  criar: (dados: InstrumentoPayload) =>
    api.post<RespostaInstrumento>('/instrumentos/', dados).then((r) => r.data),

  atualizar: (id: number, dados: InstrumentoPayload) =>
    api.put<RespostaInstrumento>(`/instrumentos/${id}/`, dados).then((r) => r.data),

  inativar: (id: number) =>
    api.post<{ mensagem: string }>(`/instrumentos/${id}/inativar/`).then((r) => r.data),
};
