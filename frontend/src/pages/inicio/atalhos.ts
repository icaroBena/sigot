/*
 * Atalhos do Início por perfil (DESIGN_SYSTEM.md, seção 10.3).
 * Só rotas que existem em routes/AppRoutes.tsx. Usuário com vários perfis
 * vê a união, sem repetir, na ordem desta lista.
 */
import type { NomeIcone } from '../../components/ui/Icone';

export interface Atalho {
  chave: string;
  rotulo: string;
  icone: NomeIcone;
  para: string;
  /** Abre em nova aba (páginas públicas, como o mural da TV). */
  novaAba?: boolean;
  perfis: string[];
}

const DOCENTES = ['ORIENTADOR', 'PROFESSOR_DISCIPLINA', 'COORDENADOR_CURSO'];

const ATALHOS: Atalho[] = [
  { chave: 'meu-tcc', rotulo: 'Meu TCC', icone: 'journal-text', para: '/meu-tcc', perfis: ['ALUNO'] },
  { chave: 'turmas', rotulo: 'Turmas', icone: 'people', para: '/turmas', perfis: ['PROFESSOR_DISCIPLINA'] },
  { chave: 'orientandos', rotulo: 'Meus orientandos', icone: 'mortarboard', para: '/orientandos', perfis: DOCENTES },
  { chave: 'bancas', rotulo: 'Bancas', icone: 'calendar-event', para: '/bancas', perfis: ['ALUNO', ...DOCENTES] },
  { chave: 'avaliacao', rotulo: 'Avaliação', icone: 'clipboard-check', para: '/instrumentos', perfis: ['PROFESSOR_DISCIPLINA'] },
  { chave: 'indicadores', rotulo: 'Indicadores', icone: 'bar-chart', para: '/dashboard', perfis: DOCENTES },
  { chave: 'match-aluno', rotulo: 'Orientadores', icone: 'diagram-3', para: '/match', perfis: ['ALUNO'] },
  { chave: 'match', rotulo: 'Match aluno-orientador', icone: 'diagram-3', para: '/match', perfis: DOCENTES },
  { chave: 'moderacao', rotulo: 'Moderar mural', icone: 'easel', para: '/mural/moderacao', perfis: ['PROFESSOR_DISCIPLINA'] },
  { chave: 'publicar', rotulo: 'Publicar no mural', icone: 'easel', para: '/mural/publicar', perfis: ['ALUNO'] },
  { chave: 'mural', rotulo: 'Mural de TCC', icone: 'easel', para: '/mural-tcc', novaAba: true, perfis: ['ORIENTADOR', 'COORDENADOR_CURSO'] },
];

export function atalhosDoUsuario(perfis: string[]): Atalho[] {
  const escolhidos = ATALHOS.filter((a) => a.perfis.some((p) => perfis.includes(p)));
  // Mesma rota com rótulos diferentes (ex.: aluno que também é docente): fica a primeira.
  const vistas = new Set<string>();
  // "Mural de TCC" público é redundante para quem já tem publicar/moderar.
  const temMuralProprio = escolhidos.some((a) => a.chave === 'moderacao' || a.chave === 'publicar');
  return escolhidos.filter((a) => {
    if (a.chave === 'mural' && temMuralProprio) return false;
    if (vistas.has(a.para)) return false;
    vistas.add(a.para);
    return true;
  });
}
