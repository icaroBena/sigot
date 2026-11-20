import { api } from './client';

// UC_011 - Mural Digital de TCC2
export interface CardMural {
  id: number;
  titulo: string;
  subtitulo: string;
  autor: string;
  curso: string;
  curso_nome: string;
  orientador: string;
  resumo: string;
  periodo: string;
  url_foto: string;
  url_banner: string;
  link_artigo: string;
  url_qr: string;
  ind_publicado: boolean;
  dt_publicacao: string;
}

export interface MinhaPublicacao {
  titulo: string;
  subtitulo: string;
  curso: string;
  orientador: string;
  txt_resumo_mural: string;
  publicacao: CardMural | null;
}

export const muralApi = {
  // P2: público (TVs e visitantes)
  trabalhos: (periodo?: string) =>
    api.get<CardMural[]>('/mural/trabalhos-tcc2/', { params: periodo ? { periodo } : {} }).then((r) => r.data),

  // FA01
  minha: () => api.get<MinhaPublicacao>('/mural/minha-publicacao/').then((r) => r.data),

  publicar: (resumo: string, foto: File | null, banner: File | null) => {
    const form = new FormData();
    form.append('txt_resumo_mural', resumo);
    if (foto) form.append('foto', foto);
    if (banner) form.append('banner', banner);
    return api.post<{ mensagem: string; publicacao: CardMural }>('/mural/minha-publicacao/', form).then((r) => r.data);
  },

  // Moderação (Professor da Disciplina)
  moderacao: () => api.get<CardMural[]>('/mural/moderacao/').then((r) => r.data),

  moderar: (id: number, ind_publicado: boolean) =>
    api.post<{ publicacao: CardMural }>(`/mural/moderacao/${id}/`, { ind_publicado }).then((r) => r.data),
};
