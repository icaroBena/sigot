import { api } from './client';

// UC_008: integração com o Google Agenda (OAuth 2.0).
export interface StatusGoogle {
  configurado: boolean;
  conectado: boolean;
  dt_conexao: string | null;
  ultimo_erro: string;
  escopo: string;
}

export const googleApi = {
  status: () => api.get<StatusGoogle>('/google/status/').then((r) => r.data),

  // Devolve a URL de consentimento do Google; o navegador é redirecionado.
  conectar: () => api.post<{ url: string }>('/google/conectar/').then((r) => r.data),

  sincronizar: () =>
    api.post<{ mensagem: string; sincronizados: number; erros: number }>('/google/sincronizar/').then((r) => r.data),

  desconectar: () => api.post<{ mensagem: string }>('/google/desconectar/').then((r) => r.data),
};
