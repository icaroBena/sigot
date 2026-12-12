/*
 * Layout das telas de entrada (login e, depois, cadastro).
 * DESIGN_SYSTEM.md, seção 11: foto da fauna amazônica (7 colunas)
 * + área de autenticação branca com o grafismo da UEA (5 colunas).
 */
import { useState, type ReactNode } from 'react';

import logoUea from '../../assets/marca/uea-logo.png';
import GrafismoUea from '../ui/GrafismoUea';
import Icone from '../ui/Icone';
import { fotoDaSessao } from './fotosEntrada';

interface Props {
  children: ReactNode;
}

export default function AuthLayout({ children }: Props) {
  const [foto] = useState(fotoDaSessao);
  const [fotoFalhou, setFotoFalhou] = useState(false);
  const ano = new Date().getFullYear();

  return (
    <div className="sg-auth">
      <div className={`sg-auth__visual${fotoFalhou ? ' sg-auth__visual--sem-foto' : ''}`}>
        {fotoFalhou ? (
          <GrafismoUea cor="var(--sg-verde-800)" altura={48} />
        ) : (
          <>
            <img
              className="sg-auth__foto"
              src={foto.src}
              alt=""
              style={{ objectPosition: foto.posicao }}
              onError={() => setFotoFalhou(true)}
            />
            <div className="sg-auth__veu" />
          </>
        )}

        <div className="sg-auth__topo">
          <div className="sg-auth__instituicao">
            <img src={logoUea} width={48} height={48} alt="Universidade do Estado do Amazonas" />
            <span className="sg-auth__instituicao-texto">
              Universidade do Estado do Amazonas
              <br />
              Escola Superior de Tecnologia
            </span>
          </div>
          {!fotoFalhou && (
            <span className="sg-etiqueta">
              <span className="fw-semibold">{foto.especie}</span>·<i>{foto.nomeCientifico}</i>
            </span>
          )}
        </div>

        <div className="sg-auth__base">
          <p className="sg-auth__sistema">
            SIGOT · Sistema Integrado de Gestão de Orientação e Trabalhos de Conclusão de Curso
          </p>
          {!fotoFalhou && foto.autor && (
            <span className="sg-etiqueta sg-auth__credito">
              <Icone nome="camera" tamanho={14} />
              Foto: {foto.autor}
            </span>
          )}
        </div>
      </div>

      <main className="sg-auth__painel">
        <GrafismoUea />
        <div className="sg-auth__conteudo">
          <div className="sg-auth__form">{children}</div>
        </div>
        {!fotoFalhou && (
          <p className="sg-auth__legenda-especie">
            Foto: {foto.especie} (<i>{foto.nomeCientifico}</i>)
          </p>
        )}
        <p className="sg-auth__rodape">© {ano} SIGOT · Universidade do Estado do Amazonas</p>
        <GrafismoUea />
      </main>
    </div>
  );
}
