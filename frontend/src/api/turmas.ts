import { api } from './client';

import type { Curso } from '../types/auth';
import type {
  Docente,
  FiltrosTurma,
  Turma,
  TurmaPayload,
} from '../types/turma';

// O backend usa PageNumberPagination (PAGE_SIZE = 20).
export interface Pagina<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

interface RespostaTurma {
  mensagem: string;
  turma: Turma;
}

interface RespostaMensagem {
  mensagem: string;
}

// Remove filtros vazios para não mandar "?ano_letivo=" ao backend.
function limparFiltros(filtros: FiltrosTurma) {
  return Object.fromEntries(
    Object.entries(filtros).filter(([, valor]) => valor !== '' && valor != null),
  );
}

export const turmasApi = {
  // UC_001, Fluxo Principal: listagem paginada de turmas ativas com filtros.
  listar: (filtros: FiltrosTurma = {}, pagina = 1) =>
    api
      .get<Pagina<Turma>>('/turmas/', {
        params: { ...limparFiltros(filtros), page: pagina },
      })
      .then((r) => r.data),

  obter: (id: number) =>
    api.get<Turma>(`/turmas/${id}/`).then((r) => r.data),

  // FA1: devolve M01 e a turma com o código de acesso gerado.
  criar: (dados: TurmaPayload) =>
    api.post<RespostaTurma>('/turmas/', dados).then((r) => r.data),

  // FA2: precisa de ts_modificacao (RN06); devolve M02.
  atualizar: (id: number, dados: TurmaPayload) =>
    api.put<RespostaTurma>(`/turmas/${id}/`, dados).then((r) => r.data),

  // FA3: exclusão lógica; devolve M04 (ou 422 com M07).
  inativar: (id: number) =>
    api
      .post<RespostaMensagem>(`/turmas/${id}/inativar/`)
      .then((r) => r.data),

  cursos: () => api.get<Curso[]>('/cursos/').then((r) => r.data),

  docentes: () => api.get<Docente[]>('/docentes/').then((r) => r.data),
};
