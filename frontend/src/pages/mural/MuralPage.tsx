import { useCallback, useEffect, useRef, useState } from 'react';
import { Button, Container } from 'react-bootstrap';

import { muralApi, type CardMural } from '../../api/mural';

// UC_011 P1-P5: rota pública /mural-tcc.
// - Grade de consulta pública ou "Exibição Institucional (Tela Cheia / TV)".
// - Carrossel troca a cada 20 s e reconsulta a cada 30 min em segundo plano.
// - Sem rede, continua exibindo o último lote salvo (RNF Confiabilidade).
const TROCA_MS = 20_000;
const RECONSULTA_MS = 30 * 60_000;
const CACHE = 'sigot-mural-cache';

function lerCache(): CardMural[] {
  try {
    return JSON.parse(localStorage.getItem(CACHE) ?? '[]');
  } catch {
    return [];
  }
}

function Card({ card, tv }: { card: CardMural; tv: boolean }) {
  // Alto contraste (WCAG AA) e fontes em vw para leitura à distância.
  const fonte = (vw: number, rem: number) => (tv ? `${vw}vw` : `${rem}rem`);
  return (
    <article
      style={{
        background: '#0b1f17', color: '#ffffff', borderRadius: tv ? 0 : 12, overflow: 'hidden',
        display: 'grid', gridTemplateColumns: tv ? '1.1fr 1fr' : '1fr', height: tv ? '100vh' : 'auto',
      }}
    >
      <div style={{ background: '#000', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <img src={card.url_banner} alt={`Banner do trabalho ${card.titulo}`}
          style={{ width: '100%', height: tv ? '100vh' : 220, objectFit: tv ? 'contain' : 'cover' }} />
      </div>
      <div style={{ padding: tv ? '3vw' : '1rem', display: 'flex', flexDirection: 'column', gap: tv ? '1.2vw' : '.5rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: tv ? '1.5vw' : '.75rem' }}>
          <img src={card.url_foto} alt={`Foto de ${card.autor}`}
            style={{ width: tv ? '7vw' : 64, height: tv ? '7vw' : 64, borderRadius: '50%', objectFit: 'cover', border: '3px solid #7ee2b8' }} />
          <div>
            <div style={{ fontSize: fonte(2, 1.1), fontWeight: 700 }}>{card.autor}</div>
            <div style={{ fontSize: fonte(1.3, .85), color: '#b9f3da' }}>
              {card.curso_nome} · TCC2 {card.periodo}
            </div>
          </div>
        </div>
        <h2 style={{ fontSize: fonte(2.6, 1.3), fontWeight: 800, margin: 0, lineHeight: 1.15 }}>{card.titulo}</h2>
        {card.subtitulo && <div style={{ fontSize: fonte(1.6, .95), color: '#d6fff0' }}>{card.subtitulo}</div>}
        <div style={{ fontSize: fonte(1.3, .85), color: '#b9f3da' }}>Orientação: {card.orientador}</div>
        <p style={{ fontSize: fonte(1.35, .9), lineHeight: 1.45, margin: 0, overflow: 'hidden' }}>{card.resumo}</p>
        {card.url_qr && (
          <div style={{ marginTop: 'auto', display: 'flex', alignItems: 'center', gap: tv ? '1vw' : '.5rem' }}>
            <img src={card.url_qr} alt="QR Code do artigo" style={{ width: tv ? '8vw' : 72, background: '#fff', padding: 4 }} />
            <span style={{ fontSize: fonte(1.1, .75), wordBreak: 'break-all' }}>{card.link_artigo}</span>
          </div>
        )}
      </div>
    </article>
  );
}

export default function MuralPage() {
  const [cards, setCards] = useState<CardMural[]>(lerCache);
  const [modoTv, setModoTv] = useState(false);
  const [atual, setAtual] = useState(0);
  const tela = useRef<HTMLDivElement>(null);

  const consultar = useCallback(async () => {
    try {
      const dados = await muralApi.trabalhos();
      setCards(dados);
      try { localStorage.setItem(CACHE, JSON.stringify(dados)); } catch { /* sem armazenamento */ }
    } catch {
      // rede oscilou: mantém o lote em cache, sem tela de erro
    }
  }, []);

  useEffect(() => {
    consultar();
    const id = window.setInterval(consultar, RECONSULTA_MS);
    return () => window.clearInterval(id);
  }, [consultar]);

  useEffect(() => {
    if (!modoTv || cards.length < 2) return;
    const id = window.setInterval(() => setAtual((i) => (i + 1) % cards.length), TROCA_MS);
    return () => window.clearInterval(id);
  }, [modoTv, cards.length]);

  useEffect(() => {
    const sair = () => { if (!document.fullscreenElement) setModoTv(false); };
    document.addEventListener('fullscreenchange', sair);
    return () => document.removeEventListener('fullscreenchange', sair);
  }, []);

  async function entrarTv() {
    setAtual(0);
    setModoTv(true);
    try { await tela.current?.requestFullscreen(); } catch { /* navegador da TV sem fullscreen: segue em tela normal */ }
  }

  if (modoTv) {
    return (
      <div ref={tela} style={{ background: '#000', minHeight: '100vh', cursor: 'none' }} onDoubleClick={() => document.exitFullscreen?.()}>
        {cards.length === 0 ? (
          <div style={{ color: '#fff', fontSize: '3vw', display: 'grid', placeItems: 'center', height: '100vh' }}>
            Mural Digital de TCC2 — UEA/EST
          </div>
        ) : (
          <Card card={cards[atual % cards.length]} tv />
        )}
      </div>
    );
  }

  return (
    <div ref={tela} style={{ background: '#06140e', minHeight: '100vh' }}>
      <Container className="py-4">
        <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
          <div style={{ color: '#fff' }}>
            <h2 className="mb-0">Mural Digital de TCC2</h2>
            <div style={{ color: '#b9f3da' }}>Trabalhos aprovados — Escola Superior de Tecnologia (UEA)</div>
          </div>
          <Button variant="light" size="lg" onClick={entrarTv}>Exibição Institucional (Tela Cheia / TV)</Button>
        </div>
        {cards.length === 0 ? (
          <p style={{ color: '#fff' }}>Ainda não há trabalhos publicados.</p>
        ) : (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '1.25rem' }}>
            {cards.map((c) => <Card key={c.id} card={c} tv={false} />)}
          </div>
        )}
      </Container>
    </div>
  );
}
