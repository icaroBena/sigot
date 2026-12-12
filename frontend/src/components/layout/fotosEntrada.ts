/*
 * Fotografias da fauna amazônica das telas de entrada (DESIGN_SYSTEM.md, seção 11.3).
 *
 * PENDENTE (time): registrar a origem e o autor de cada foto e confirmar
 * que a licença permite o uso. Quando o autor for conhecido, preencha
 * `autor` e a etiqueta "Foto: ..." passa a aparecer sozinha.
 */
import macacoDeCheiro from '../../assets/login/macaco-de-cheiro.webp';
import oncaPintada from '../../assets/login/onca-pintada.webp';
import papagaio from '../../assets/login/papagaio.webp';

export interface FotoEntrada {
  src: string;
  especie: string;
  nomeCientifico: string;
  /** Enquadramento para o animal não ser cortado (object-position). */
  posicao: string;
  autor: string | null;
}

export const FOTOS_ENTRADA: FotoEntrada[] = [
  { src: oncaPintada, especie: 'Onça-pintada', nomeCientifico: 'Panthera onca', posicao: '30% 45%', autor: null },
  { src: macacoDeCheiro, especie: 'Macaco-de-cheiro', nomeCientifico: 'Saimiri sp.', posicao: '62% 35%', autor: null },
  { src: papagaio, especie: 'Papagaio-do-mangue', nomeCientifico: 'Amazona amazonica', posicao: '45% 30%', autor: null },
];

const CHAVE = 'sigot.fotoEntrada';

/**
 * Uma foto por visita: sorteada na primeira vez e guardada na sessão,
 * para não trocar a cada erro de senha ou ao ir do login ao cadastro.
 */
export function fotoDaSessao(): FotoEntrada {
  try {
    const salvo = sessionStorage.getItem(CHAVE);
    const foto = salvo === null ? undefined : FOTOS_ENTRADA[Number(salvo)];
    if (foto) return foto;
    const sorteado = Math.floor(Math.random() * FOTOS_ENTRADA.length);
    sessionStorage.setItem(CHAVE, String(sorteado));
    return FOTOS_ENTRADA[sorteado];
  } catch {
    // sessionStorage indisponível (ex.: navegação privada restrita): usa a primeira.
    return FOTOS_ENTRADA[0];
  }
}
