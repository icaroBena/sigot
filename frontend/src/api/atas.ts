import { api } from './client';

import type { Assiduidade, Ata, AtaPayload, RespostaAta } from '../types/ata';

// UC_006 - Gerenciar Atas de Orientação e Assiduidade
export const atasApi = {
  listarDoTcc: (idTcc: number) =>
    api.get<Ata[]>(`/tccs/${idTcc}/atas/`).then((r) => r.data),

  // P4: POST /tccs/{id}/atas/
  registrar: (idTcc: number, dados: AtaPayload) =>
    api.post<RespostaAta>(`/tccs/${idTcc}/atas/`, dados).then((r) => r.data),

  // Ajuste pelo aluno (bloqueado se VALIDADA: FE02 / MSG05)
  atualizar: (idAta: number, dados: AtaPayload) =>
    api.put<RespostaAta>(`/atas/${idAta}/`, dados).then((r) => r.data),

  // FA01 A1.3
  validar: (idAta: number) =>
    api.patch<RespostaAta>(`/atas/${idAta}/validar/`).then((r) => r.data),

  // FA01 A1.4
  devolver: (idAta: number, txt_obs_devolucao: string) =>
    api
      .patch<RespostaAta>(`/atas/${idAta}/devolver/`, { txt_obs_devolucao })
      .then((r) => r.data),

  // FA02
  assiduidade: (idTurma: number) =>
    api.get<Assiduidade>(`/turmas/${idTurma}/assiduidade/`).then((r) => r.data),
};
