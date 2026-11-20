
import type { AxiosResponse } from 'axios';
import { api } from './client';

import type {
  AlunoBusca,
  Matricula,
  MinhaMatricula,
} from '../types/matricula';

interface Pagina<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

interface RespostaAutoInscricao {
  mensagem: string;
  matricula: Matricula;
}

interface RespostaInclusao {
  mensagem: string;
  matricula: Matricula;
}

interface RespostaRemocao {
  mensagem: string;
}

export const matriculasApi = {
  autoInscrever: (cod_acesso: string) =>
    api
      .post<RespostaAutoInscricao>('/matriculas/auto-inscricao/', {
        cod_acesso,
      })
      .then(
        (response: AxiosResponse<RespostaAutoInscricao>) => response.data,
      ),

  minhas: () =>
    api
      .get<Pagina<MinhaMatricula>>('/matriculas/minhas/')
      .then(
        (response: AxiosResponse<Pagina<MinhaMatricula>>) => response.data,
      ),

  listarDaTurma: (idTurma: number) =>
    api
      .get<Matricula[]>(`/turmas/${idTurma}/matriculas/`)
      .then(
        (response: AxiosResponse<Matricula[]>) => response.data,
      ),

  buscarAlunos: (search: string) =>
    api
      .get<Pagina<AlunoBusca>>('/usuarios/alunos/', {
        params: { search },
      })
      .then(
        (response: AxiosResponse<Pagina<AlunoBusca>>) => response.data,
      ),

  incluir: (idTurma: number, id_aluno: number) =>
    api
      .post<RespostaInclusao>(`/turmas/${idTurma}/matriculas/`, {
        id_aluno,
      })
      .then(
        (response: AxiosResponse<RespostaInclusao>) => response.data,
      ),

  remover: (
    idTurma: number,
    idAluno: number,
    justificativa: string,
  ) =>
    api
      .post<RespostaRemocao>(
        `/turmas/${idTurma}/matriculas/${idAluno}/remover/`,
        {
          txt_justificativa_remocao: justificativa,
        },
      )
      .then(
        (response: AxiosResponse<RespostaRemocao>) => response.data,
      ),
};
