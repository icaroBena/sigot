import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Alert, Badge, Button, Card, Container, Form, Modal, Spinner } from 'react-bootstrap';
import { useParams } from 'react-router-dom';

import { planilhaApi } from '../../api/bancas';
import { MSG } from '../../messages';
import type { NotaEnviada, Planilha } from '../../types/banca';

// UC_009 P1-P4: "Planilha Digital de Avaliação de Banca".
// - Funciona por link seguro (examinador externo não precisa de login).
// - Auto-save a cada alteração; rascunho também fica no aparelho (FE03).
// - Sem rede: guarda localmente e sincroniza quando a conexão volta (MSG05).

type Rascunho = { notas: Record<number, string>; parecer: string };

const chaveLocal = (token: string) => `sigot-planilha-${token}`;

function lerLocal(token: string): Rascunho | null {
  try {
    return JSON.parse(localStorage.getItem(chaveLocal(token)) ?? 'null');
  } catch {
    return null;
  }
}

function numero(valor: string) {
  return Number(String(valor).replace(',', '.'));
}

export default function PlanilhaPage() {
  const { token = '' } = useParams<{ token: string }>();

  const [planilha, setPlanilha] = useState<Planilha | null>(null);
  const [notas, setNotas] = useState<Record<number, string>>({});
  const [parecer, setParecer] = useState('');
  const [errosNota, setErrosNota] = useState<Record<number, string>>({});
  const [erro, setErro] = useState('');
  const [aviso, setAviso] = useState('');
  const [estadoSave, setEstadoSave] = useState<'salvo' | 'salvando' | 'pendente' | 'offline'>('salvo');
  const [confirmar, setConfirmar] = useState(false);
  const [submetendo, setSubmetendo] = useState(false);

  const pendente = useRef(false);
  const temporizador = useRef<number | undefined>(undefined);

  // Carrega do servidor e mescla com rascunho local ainda não enviado.
  useEffect(() => {
    planilhaApi
      .obter(token)
      .then((dados) => {
        setPlanilha(dados);
        const doServidor: Record<number, string> = {};
        dados.criterios.forEach((c) => {
          if (c.vl_nota !== null) doServidor[c.id] = String(c.vl_nota);
        });
        const local = dados.pode_editar ? lerLocal(token) : null;
        setNotas({ ...doServidor, ...(local?.notas ?? {}) });
        setParecer(local?.parecer ?? dados.membro.txt_parecer_avaliador ?? '');
        if (local) pendente.current = true;
      })
      .catch((e) => setErro(e.response?.data?.detail || 'Não foi possível abrir a planilha.'));
  }, [token]);

  const corpo = useCallback(
    (): NotaEnviada[] => Object.entries(notas).filter(([, v]) => v !== '').map(([id, v]) => ({ id_criterio: Number(id), vl_nota: v })),
    [notas],
  );

  const sincronizar = useCallback(async () => {
    if (!planilha?.pode_editar || !pendente.current) return;
    if (!navigator.onLine) {
      setEstadoSave('offline');
      return;
    }
    const estavaOffline = estadoSave === 'offline';
    try {
      setEstadoSave('salvando');
      const atualizada = await planilhaApi.rascunho(token, corpo(), parecer);
      pendente.current = false;
      localStorage.removeItem(chaveLocal(token));
      setPlanilha(atualizada);
      setEstadoSave('salvo');
      if (estavaOffline) setAviso(MSG.defesa.MSG05);
    } catch (e: any) {
      if (!e.response) {
        setEstadoSave('offline'); // rede caiu: mantém o rascunho local
      } else {
        setEstadoSave('pendente');
        setErro(e.response.data?.detail || 'Não foi possível salvar o rascunho.');
      }
    }
  }, [planilha, token, corpo, parecer, estadoSave]);

  // Auto-save: grava local na hora e envia ao servidor após 1,5 s sem digitar.
  function alterado(novasNotas: Record<number, string>, novoParecer: string) {
    pendente.current = true;
    setEstadoSave('pendente');
    try {
      localStorage.setItem(chaveLocal(token), JSON.stringify({ notas: novasNotas, parecer: novoParecer }));
    } catch {
      // armazenamento indisponível: segue só com o servidor
    }
    window.clearTimeout(temporizador.current);
    temporizador.current = window.setTimeout(() => sincronizar(), 1500);
  }

  useEffect(() => {
    const voltar = () => sincronizar();
    window.addEventListener('online', voltar);
    return () => window.removeEventListener('online', voltar);
  }, [sincronizar]);

  useEffect(() => {
    if (pendente.current) {
      window.clearTimeout(temporizador.current);
      temporizador.current = window.setTimeout(() => sincronizar(), 1500);
    }
  }, [notas, parecer]); // eslint-disable-line react-hooks/exhaustive-deps

  function mudarNota(id: number, valor: string, maximo: string) {
    const limpo = valor.replace(/[^\d.,]/g, '');
    const n = numero(limpo);
    const erros = { ...errosNota };
    // FE02: bloqueia localmente fora de 0..máximo (MSG04).
    if (limpo !== '' && (Number.isNaN(n) || n < 0 || n > numero(maximo))) {
      erros[id] = MSG.defesa.MSG04;
      setErrosNota(erros);
      return;
    }
    delete erros[id];
    setErrosNota(erros);
    const novas = { ...notas, [id]: limpo };
    setNotas(novas);
    alterado(novas, parecer);
  }

  // Nota ponderada individual em tempo real (mesma fórmula do backend, RN01).
  const notaTela = useMemo(() => {
    if (!planilha) return null;
    const cs = planilha.criterios;
    if (cs.some((c) => notas[c.id] === undefined || notas[c.id] === '')) return null;
    const somaPesos = cs.reduce((s, c) => s + numero(c.vl_peso), 0);
    const soma = cs.reduce((s, c) => s + (numero(notas[c.id]) / numero(c.vl_nota_max)) * 10 * numero(c.vl_peso), 0);
    return somaPesos ? (Math.round((soma / somaPesos) * 100) / 100).toFixed(2).replace('.', ',') : null;
  }, [planilha, notas]);

  async function submeter() {
    try {
      setSubmetendo(true);
      setErro('');
      const resposta = await planilhaApi.submeter(token, corpo(), parecer);
      localStorage.removeItem(chaveLocal(token));
      pendente.current = false;
      setPlanilha(resposta.planilha);
      setAviso(resposta.mensagem);
      setConfirmar(false);
    } catch (e: any) {
      setErro(e.response?.data?.detail || 'Sem conexão: tente submeter novamente quando a rede voltar.');
      setConfirmar(false);
    } finally {
      setSubmetendo(false);
    }
  }

  if (!planilha) {
    return (
      <Container className="py-4" style={{ maxWidth: '48rem' }}>
        {erro ? <Alert variant="danger">{erro}</Alert> : <div className="text-center"><Spinner animation="border" /></div>}
      </Container>
    );
  }

  const { trabalho, membro, banca } = planilha;
  const editavel = planilha.pode_editar;
  const [ano, mes, dia] = banca.dt_defesa.split('-');

  return (
    <Container className="py-3" style={{ maxWidth: '48rem' }}>
      <h4 className="mb-1">Planilha Digital de Avaliação</h4>
      <p className="text-muted small mb-3">
        {membro.nome} · {membro.papel} · Defesa em {dia}/{mes}/{ano}, {banca.hr_inicio.slice(0, 5)}
      </p>

      {erro && <Alert variant="danger" dismissible onClose={() => setErro('')}>{erro}</Alert>}
      {aviso && <Alert variant="success" dismissible onClose={() => setAviso('')}>{aviso}</Alert>}
      {estadoSave === 'offline' && (
        <Alert variant="warning">Sem conexão. Suas notas estão guardadas neste aparelho e serão enviadas quando a rede voltar.</Alert>
      )}
      {membro.ind_submetido && (
        <Alert variant="info">Avaliação submetida. Nota individual: <strong>{membro.vl_nota_individual}</strong>.</Alert>
      )}
      {!membro.ind_submetido && !editavel && banca.status_banca !== 'CONCLUIDA' && (
        <Alert variant="info">A planilha abre para edição no dia da defesa.</Alert>
      )}

      <Card className="mb-3">
        <Card.Body className="small">
          <strong>{trabalho.titulo}</strong>{trabalho.subtitulo && `: ${trabalho.subtitulo}`}
          <div>{trabalho.aluno} · {trabalho.curso}</div>
          <div>{trabalho.nivel_tcc} · {trabalho.modalidade}</div>
        </Card.Body>
      </Card>

      {planilha.criterios.map((c) => (
        <Card key={c.id} className="mb-2">
          <Card.Body>
            <div className="d-flex justify-content-between gap-2">
              <div>
                <strong>{c.nom_criterio}</strong>
                <div className="small text-muted">{c.des_criterio}</div>
                <div className="small">Peso {c.vl_peso} · máx. {c.vl_nota_max}</div>
              </div>
              <Form.Control
                inputMode="decimal"
                aria-label={`Nota de ${c.nom_criterio}`}
                placeholder={`0,00 a ${c.vl_nota_max}`}
                style={{ maxWidth: '7rem', fontSize: '1.2rem' }}
                value={notas[c.id] ?? ''}
                disabled={!editavel}
                isInvalid={!!errosNota[c.id]}
                onChange={(e) => mudarNota(c.id, e.target.value, c.vl_nota_max)}
              />
            </div>
            {errosNota[c.id] && <div className="invalid-feedback d-block">{errosNota[c.id]}</div>}
          </Card.Body>
        </Card>
      ))}

      <Form.Group className="my-3" controlId="parecer">
        <Form.Label>Parecer do avaliador</Form.Label>
        <Form.Control
          as="textarea" rows={4} maxLength={1000}
          placeholder="Observações e recomendações..."
          value={parecer}
          disabled={!editavel}
          onChange={(e) => {
            setParecer(e.target.value);
            alterado(notas, e.target.value);
          }}
        />
      </Form.Group>

      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 sticky-bottom bg-body py-2 border-top">
        <div>
          Nota ponderada: <strong className="fs-5">{notaTela ?? '—'}</strong>{' '}
          {editavel && (
            <Badge bg={estadoSave === 'salvo' ? 'success' : estadoSave === 'offline' ? 'warning' : 'secondary'} text={estadoSave === 'offline' ? 'dark' : undefined}>
              {{ salvo: 'Salvo', salvando: 'Salvando...', pendente: 'Alterações não salvas', offline: 'Offline' }[estadoSave]}
            </Badge>
          )}
        </div>
        {editavel && (
          <Button size="lg" disabled={notaTela === null || submetendo} onClick={() => setConfirmar(true)}>
            Submeter Avaliação Individual
          </Button>
        )}
      </div>

      <Modal show={confirmar} onHide={() => !submetendo && setConfirmar(false)} centered>
        <Modal.Header closeButton={!submetendo}>
          <Modal.Title>Submeter avaliação</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          Sua nota ponderada é <strong>{notaTela}</strong>. Depois de submeter, a avaliação não pode ser alterada.
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setConfirmar(false)} disabled={submetendo}>Voltar</Button>
          <Button onClick={submeter} disabled={submetendo}>{submetendo ? 'Enviando...' : 'Confirmar'}</Button>
        </Modal.Footer>
      </Modal>
    </Container>
  );
}
