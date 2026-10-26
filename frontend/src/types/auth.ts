export interface Usuario {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  matricula: string;
  curso_origem: string | null;
  perfis: string[];
}

export interface Curso {
  id: number;
  sigla: string;
  nome: string;
}