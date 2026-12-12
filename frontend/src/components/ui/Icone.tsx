/*
 * Ícones de interface do SIGOT (DESIGN_SYSTEM.md, seção 13).
 * Desenhos simples em SVG, de traço, sem biblioteca externa.
 * Para incluir um ícone novo, acrescente o desenho em DESENHOS
 * e o nome na tabela 13.3 do design system.
 */
import type { ReactNode } from 'react';

const DESENHOS = {
  envelope: (
    <>
      <rect x="3" y="5" width="18" height="14" rx="2" />
      <path d="M3.5 6.5 12 13l8.5-6.5" />
    </>
  ),
  lock: (
    <>
      <rect x="5" y="11" width="14" height="10" rx="2" />
      <path d="M8 11V7.5a4 4 0 0 1 8 0V11" />
    </>
  ),
  eye: (
    <>
      <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="3" />
    </>
  ),
  'eye-slash': (
    <>
      <path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="3" />
      <path d="M3 3l18 18" />
    </>
  ),
  camera: (
    <>
      <path d="M4 8h3l2-3h6l2 3h3a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1Z" />
      <circle cx="12" cy="13.5" r="3.5" />
    </>
  ),
  // Meu TCC
  'journal-text': (
    <>
      <rect x="5" y="3" width="14" height="18" rx="2" />
      <path d="M9 8h6M9 12h6M9 16h3.5" />
    </>
  ),
  // Turmas
  people: (
    <>
      <circle cx="9" cy="8" r="3" />
      <path d="M3.5 19.5a5.5 5.5 0 0 1 11 0" />
      <circle cx="17" cy="9" r="2.5" />
      <path d="M16.2 14.1a4.5 4.5 0 0 1 4.8 4.9" />
    </>
  ),
  // Orientação / orientandos
  mortarboard: (
    <>
      <path d="M2 9.5 12 5l10 4.5L12 14 2 9.5Z" />
      <path d="M6 11.5V16c0 1.5 2.7 3 6 3s6-1.5 6-3v-4.5" />
      <path d="M22 9.5V15" />
    </>
  ),
  // Bancas
  'calendar-event': (
    <>
      <rect x="3" y="5" width="18" height="16" rx="2" />
      <path d="M3 10h18M8 3v4M16 3v4" />
      <rect x="13.5" y="13.5" width="4" height="4" rx="0.5" />
    </>
  ),
  // Integrações (Google Agenda)
  'calendar-plus': (
    <>
      <rect x="3" y="5" width="18" height="16" rx="2" />
      <path d="M3 10h18M8 3v4M16 3v4M12 13v5M9.5 15.5h5" />
    </>
  ),
  // Avaliação / instrumentos
  'clipboard-check': (
    <>
      <rect x="5" y="4" width="14" height="17" rx="2" />
      <rect x="9" y="2.5" width="6" height="3.5" rx="1" />
      <path d="m9 13.5 2 2 4-4" />
    </>
  ),
  // Indicadores
  'bar-chart': (
    <>
      <path d="M4 20h16" />
      <rect x="6" y="11" width="3" height="6" />
      <rect x="11" y="6" width="3" height="11" />
      <rect x="16" y="13" width="3" height="4" />
    </>
  ),
  // Match aluno-orientador
  'diagram-3': (
    <>
      <circle cx="6" cy="6" r="2.5" />
      <circle cx="18" cy="6" r="2.5" />
      <circle cx="12" cy="18" r="2.5" />
      <path d="M7.3 8.2 10.7 15.8M16.7 8.2l-3.4 7.6" />
    </>
  ),
  // Mural
  easel: (
    <>
      <rect x="3" y="4" width="18" height="12" rx="1" />
      <path d="M12 2v2M12 16v5M8 21l4-5 4 5" />
    </>
  ),
  // Perfil acadêmico (Lattes)
  'person-badge': (
    <>
      <rect x="5" y="3" width="14" height="18" rx="2" />
      <circle cx="12" cy="10" r="3" />
      <path d="M8.5 17.5a3.5 3.5 0 0 1 7 0" />
    </>
  ),
  'box-arrow-right': (
    <>
      <path d="M14 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4" />
      <path d="m10 16-4-4 4-4M6 12h10" />
    </>
  ),
  'box-arrow-up-right': (
    <>
      <path d="M14 4h6v6M20 4l-9 9" />
      <path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" />
    </>
  ),
  'plus-lg': <path d="M12 5v14M5 12h14" />,
  'chevron-right': <path d="m9 6 6 6-6 6" />,
} satisfies Record<string, ReactNode>;

export type NomeIcone = keyof typeof DESENHOS;

interface Props {
  nome: NomeIcone;
  tamanho?: number;
  className?: string;
}

/** Ícone decorativo: o texto ao lado (ou o aria-label do botão) dá o significado. */
export default function Icone({ nome, tamanho = 16, className }: Props) {
  return (
    <svg
      width={tamanho}
      height={tamanho}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      className={className}
    >
      {DESENHOS[nome]}
    </svg>
  );
}
