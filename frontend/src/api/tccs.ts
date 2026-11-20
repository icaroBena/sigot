import { api } from './client';
import type { Pagina } from './turmas';

import type {
  MeuTcc,
  OrientadorAtivo,
  PerfilDocente,
  RespostaTcc,
  RespostaVinculo,
  Tcc,
  TccPayload,
} from '../types/tcc';

export const tccsApi = {
  // UC_003 - Fluxo Principal
  meu: () => api.get<MeuTcc>('/tccs/meu/').then((r) => r.data),

  obter: (id: number) => api.get<Tcc>(`/tccs/${id}/`).then((r) => r.data),

  // "Projetos da Turma" (id_turma) ou "Meus orientandos" (papel=orientando)
  listar: (params: { id_turma?: number; papel?: 'orientando'; page?: number } = {}) =>
    api.get<Pagina<Tcc>>('/tccs/', { params }).then((r) => r.data),

  // FA1 (dispara o UC_004)
  criar: (dados: TccPayload) =>
    api.post<RespostaTcc>('/tccs/', dados).then((r) => r.data),

  // FA2 (precisa de ts_modificacao)
  atualizar: (id: number, dados: TccPayload) =>
    api.put<RespostaTcc>(`/tccs/${id}/`, dados).then((r) => r.data),

  // FA3
  cancelar: (id: number) =>
    api.post<{ mensagem: string }>(`/tccs/${id}/cancelar/`).then((r) => r.data),

  // UC_004 P4: indicar orientador num TCC que está sem orientador
  indicarOrientador: (id: number, id_orientador: number) =>
    api
      .post<RespostaVinculo>(`/tccs/${id}/vinculo-orientacao/`, { id_orientador })
      .then((r) => r.data),

  // UC_004 FA02 (Professor da Disciplina)
  substituirOrientador: (id: number, id_docente: number, txt_motivo_troca: string) =>
    api
      .post<RespostaVinculo>(`/tccs/${id}/substituir-orientador/`, {
        id_docente,
        txt_motivo_troca,
      })
      .then((r) => r.data),
};

export const docentesApi = {
  // UC_004 P2 (+ ranking por área, decisão de escopo 3)
  orientadoresAtivos: (params: { area?: string; id_turma?: number } = {}) =>
    api
      .get<OrientadorAtivo[]>('/docentes/orientadores-ativos/', { params })
      .then((r) => r.data),

  // UC_005 P1-P6
  meuPerfil: () => api.get<PerfilDocente>('/docentes/perfil/').then((r) => r.data),

  salvarPerfil: (dados: PerfilDocente) =>
    api
      .put<{ mensagem: string; perfil: PerfilDocente }>('/docentes/perfil/', dados)
      .then((r) => r.data),
};
