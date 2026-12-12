/*
 * Grafismo de triângulos da UEA (DESIGN_SYSTEM.md, seção 11.4).
 * Faixa de triângulos alternados (vazado para baixo, cheio para cima)
 * entre duas linhas, redesenhada a partir do banner da universidade.
 * É só decoração: fica escondido do leitor de tela.
 */
import { useId } from 'react';

interface Props {
  cor?: string;
  altura?: number;
  className?: string;
}

export default function GrafismoUea({ cor = 'var(--sg-verde-100)', altura = 24, className = '' }: Props) {
  // O id do React pode ter caracteres que quebram o url(#...) do SVG.
  const id = `sg-grafismo-${useId().replace(/[^a-zA-Z0-9_-]/g, '')}`;
  // O desenho base tem 24px de altura; outras alturas são uma escala dele.
  const escala = altura / 24;

  return (
    <svg
      className={`sg-grafismo ${className}`}
      height={altura}
      aria-hidden="true"
      focusable="false"
    >
      <defs>
        <pattern
          id={id}
          width="20"
          height="24"
          patternUnits="userSpaceOnUse"
          patternTransform={`scale(${escala})`}
        >
          <rect x="0" y="0" width="20" height="2" fill={cor} />
          <rect x="0" y="22" width="20" height="2" fill={cor} />
          <polygon points="3,5.5 17,5.5 10,18" fill="none" stroke={cor} strokeWidth="1.6" />
          <polygon points="-8,19 8,19 0,5" fill={cor} />
          <polygon points="12,19 28,19 20,5" fill={cor} />
        </pattern>
      </defs>
      <rect width="100%" height="100%" fill={`url(#${id})`} />
    </svg>
  );
}
