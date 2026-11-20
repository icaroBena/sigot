import { api } from './client';

import type { Turma } from '../types/turma';

// O backend usa PageNumberPagination (PAGE_SIZE = 20), mas aceitamos
// também um array simples caso a paginação seja desligada no futuro.
interface Pagina<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

type RespostaLista<T> = Pagina<T> | T[];

export const turmasApi = {
  // Busca todas as páginas e devolve um único array de turmas.
  listar: async (): Promise<Turma[]> => {
    const turmas: Turma[] = [];
    let pagina = 1;

    while (true) {
      const { data } = await api.get<RespostaLista<Turma>>('/turmas/', {
        params: { page: pagina },
      });

      if (Array.isArray(data)) return data;

      turmas.push(...data.results);
      if (!data.next) return turmas;
      pagina += 1;
    }
  },
};
