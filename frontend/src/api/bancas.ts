import { api } from './client';

import type {
  AgendarBancaPayload,
  AvaliadorExterno,
  Banca,
  DadosAgenda,
  NotaEnviada,
  Planilha,
  RespostaBanca,
  VerificacaoDocumento,
} from '../types/banca';
import type { Tcc } from '../types/tcc';

// Baixa um PDF autenticado (o JWT vai no cabeçalho, por isso não é um <a href>).
async function baixarPdf(url: string, nomePadrao: string) {
  const resposta = await api.get(url, { responseType: 'blob' });
  const disposicao = String(resposta.headers['content-disposition'] ?? '');
  const nome = /filename="?([^";]+)"?/.exec(disposicao)?.[1] ?? nomePadrao;
  const link = document.createElement('a');
  link.href = URL.createObjectURL(resposta.data);
  link.download = nome;
  link.click();
  URL.revokeObjectURL(link.href);
}

// UC_008 - Agendar Banca Examinadora
export const bancasApi = {
  listar: (status_banca?: string) =>
    api.get<Banca[]>('/bancas/', { params: status_banca ? { status_banca } : {} }).then((r) => r.data),

  obter: (id: number) => api.get<Banca>(`/bancas/${id}/`).then((r) => r.data),

  // P5
  agendar: (dados: AgendarBancaPayload) =>
    api.post<RespostaBanca>('/bancas/', dados).then((r) => r.data),

  // FA02
  reagendar: (id: number, dados: DadosAgenda) =>
    api.put<RespostaBanca>(`/bancas/${id}/`, dados).then((r) => r.data),

  // CMB_TRABALHO_ALUNO
  trabalhosDisponiveis: () =>
    api.get<Tcc[]>('/bancas/trabalhos-disponiveis/').then((r) => r.data),

  // FA01
  buscarExternos: (search: string) =>
    api.get<AvaliadorExterno[]>('/bancas/avaliadores-externos/', { params: { search } }).then((r) => r.data),

  cadastrarExterno: (dados: Omit<AvaliadorExterno, 'id'>) =>
    api.post<AvaliadorExterno>('/bancas/avaliadores-externos/', dados).then((r) => r.data),

  // UC_009
  minhaPlanilha: (id: number) =>
    api.get<{ token: string }>(`/bancas/${id}/minha-planilha/`).then((r) => r.data),

  consolidar: (id: number, txt_ressalvas: string) =>
    api
      .post<RespostaBanca & { cod_verificacao_ata: string }>(`/bancas/${id}/consolidar/`, { txt_ressalvas })
      .then((r) => r.data),

  baixarAta: (id: number) => baixarPdf(`/bancas/${id}/ata/`, 'ata_avaliacao.pdf'),

  baixarDeclaracao: (id: number) => baixarPdf(`/bancas/${id}/declaracao/`, 'declaracao_participacao.pdf'),

  encaminharTcc2: (id: number) =>
    api
      .post<{ mensagem: string; aviso: string; status_transicao: string }>(`/bancas/${id}/encaminhar-tcc2/`)
      .then((r) => r.data),
};

// UC_009: planilha por link seguro (sem login) e verificação pública.
export const planilhaApi = {
  obter: (token: string) => api.get<Planilha>(`/planilha/${token}/`).then((r) => r.data),

  rascunho: (token: string, notas: NotaEnviada[], txt_parecer_avaliador: string) =>
    api.put<Planilha>(`/planilha/${token}/rascunho/`, { notas, txt_parecer_avaliador }).then((r) => r.data),

  submeter: (token: string, notas: NotaEnviada[], txt_parecer_avaliador: string) =>
    api
      .post<{ mensagem: string; planilha: Planilha }>(`/planilha/${token}/submeter/`, { notas, txt_parecer_avaliador })
      .then((r) => r.data),
};

export const documentosApi = {
  verificar: (codigo: string) =>
    api.get<VerificacaoDocumento>(`/documentos/verificar/${encodeURIComponent(codigo)}/`).then((r) => r.data),

  conferirArquivo: (codigo: string, arquivo: File) => {
    const form = new FormData();
    form.append('arquivo', arquivo);
    return api
      .post<{ autentico: boolean }>(`/documentos/verificar/${encodeURIComponent(codigo)}/`, form)
      .then((r) => r.data);
  },
};
