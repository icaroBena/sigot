/*
 * Rótulos de exibição dos perfis (DESIGN_SYSTEM.md, seção 14.2).
 * As constantes do backend (ALUNO, ORIENTADOR...) não aparecem na tela.
 */
export const ROTULO_PERFIL: Record<string, string> = {
  ALUNO: 'Aluno',
  ORIENTADOR: 'Orientador',
  PROFESSOR_DISCIPLINA: 'Professor da disciplina',
  COORDENADOR_CURSO: 'Coordenador de curso',
};

/** Ordem de responsabilidade: o primeiro perfil que o usuário tiver é o "principal". */
export const ORDEM_PERFIS = ['PROFESSOR_DISCIPLINA', 'COORDENADOR_CURSO', 'ORIENTADOR', 'ALUNO'];

export function perfisOrdenados(perfis: string[]): string[] {
  return ORDEM_PERFIS.filter((p) => perfis.includes(p));
}

export const PERFIS_DOCENTES = ['ORIENTADOR', 'PROFESSOR_DISCIPLINA', 'COORDENADOR_CURSO'];
