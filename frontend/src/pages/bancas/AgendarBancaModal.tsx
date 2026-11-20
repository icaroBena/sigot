import { useEffect, useMemo, useState } from 'react';
import { Alert, Badge, Button, CloseButton, Col, Form, Modal, Row } from 'react-bootstrap';

import { bancasApi } from '../../api/bancas';
import { docentesApi } from '../../api/tccs';
import type { AvaliadorExterno, Banca, DadosAgenda, RespostaBanca } from '../../types/banca';
import type { OrientadorAtivo, Tcc } from '../../types/tcc';
import ExaminadorExternoModal from './ExaminadorExternoModal';

// UC_008: P1-P10 ("Agendar Nova Banca") e FA02 ("Reagendar / Editar").
interface Props {
  show: boolean;
  banca: Banca | null; // null = novo agendamento
  onHide: () => void;
  onSalvo: (resposta: RespostaBanca) => void;
}

type Erros = Partial<Record<keyof DadosAgenda | 'id_tcc' | 'membros', string>>;

function formatarData(iso: string | null) {
  if (!iso) return '—';
  const [a, m, d] = iso.split('-');
  return `${d}/${m}/${a}`;
}

export default function AgendarBancaModal({ show, banca, onHide, onSalvo }: Props) {
  const reagendando = banca !== null;

  const [trabalhos, setTrabalhos] = useState<Tcc[]>([]);
  const [docentes, setDocentes] = useState<OrientadorAtivo[]>([]);
  const [idTcc, setIdTcc] = useState('');
  const [internos, setInternos] = useState<OrientadorAtivo[]>([]);
  const [externos, setExternos] = useState<AvaliadorExterno[]>([]);
  const [buscaInterno, setBuscaInterno] = useState('');
  const [agenda, setAgenda] = useState<DadosAgenda>({ dt_defesa: '', hr_inicio: '', hr_fim: '', txt_local_link: '' });

  const [mostrarExterno, setMostrarExterno] = useState(false);
  const [erros, setErros] = useState<Erros>({});
  const [erro, setErro] = useState('');
  const [salvando, setSalvando] = useState(false);

  useEffect(() => {
    if (!show) return;
    setErros({});
    setErro('');
    setBuscaInterno('');

    if (banca) {
      setAgenda({
        dt_defesa: banca.dt_defesa,
        hr_inicio: banca.hr_inicio.slice(0, 5),
        hr_fim: banca.hr_fim.slice(0, 5),
        txt_local_link: banca.txt_local_link,
      });
      return;
    }

    setIdTcc('');
    setInternos([]);
    setExternos([]);
    setAgenda({ dt_defesa: '', hr_inicio: '', hr_fim: '', txt_local_link: '' });
    bancasApi.trabalhosDisponiveis().then(setTrabalhos).catch(() => setErro('Não foi possível carregar os trabalhos.'));
    docentesApi.orientadoresAtivos().then(setDocentes).catch(() => setDocentes([]));
  }, [show, banca]);

  const tcc = trabalhos.find((t) => String(t.id) === idTcc) ?? null;

  // TXT_BUSCA_INTERNO: docentes com Lattes, exceto o orientador e os já escolhidos.
  const sugestoes = useMemo(() => {
    const termo = buscaInterno.trim().toLowerCase();
    if (termo.length < 2) return [];
    return docentes
      .filter((d) => d.id !== tcc?.orientador?.id && !internos.some((i) => i.id === d.id))
      .filter((d) => d.nome.toLowerCase().includes(termo) || d.email.toLowerCase().includes(termo))
      .slice(0, 8);
  }, [buscaInterno, docentes, internos, tcc]);

  function alterarAgenda(campo: keyof DadosAgenda, valor: string) {
    setAgenda((a) => ({ ...a, [campo]: valor }));
    setErros((e) => ({ ...e, [campo]: undefined }));
  }

  async function confirmar() {
    setErro('');
    const locais: Erros = {};
    if (!reagendando && !idTcc) locais.id_tcc = 'Selecione o aluno e trabalho de TCC.';
    if (!reagendando && internos.length + externos.length === 0) locais.membros = 'Adicione ao menos um examinador (interno ou externo) à banca.';
    if (!agenda.dt_defesa) locais.dt_defesa = 'Informe a data da defesa.';
    if (!agenda.hr_inicio) locais.hr_inicio = 'Informe o horário de início.';
    if (!agenda.hr_fim) locais.hr_fim = 'Informe o horário de término.';
    else if (agenda.hr_inicio && agenda.hr_fim <= agenda.hr_inicio) locais.hr_fim = 'O término deve ser após o início.';
    if (!agenda.txt_local_link.trim()) locais.txt_local_link = 'Informe a sala física ou o link virtual.';
    if (Object.keys(locais).length) {
      setErros(locais);
      return;
    }

    const dados: DadosAgenda = { ...agenda, txt_local_link: agenda.txt_local_link.trim() };

    try {
      setSalvando(true);
      const resposta = reagendando
        ? await bancasApi.reagendar(banca.id, dados)
        : await bancasApi.agendar({
            ...dados,
            id_tcc: Number(idTcc),
            ids_docentes: internos.map((i) => i.id),
            ids_externos: externos.map((e) => e.id),
          });
      onSalvo(resposta);
    } catch (error: any) {
      const data = error.response?.data ?? {};
      if (data.campo && data.campo !== 'membros') {
        setErros({ [data.campo]: data.detail } as Erros);
      } else if (error.response?.status === 400 && !data.detail) {
        const api: Erros = {};
        for (const [campo, msgs] of Object.entries(data)) api[campo as keyof Erros] = Array.isArray(msgs) ? String(msgs[0]) : String(msgs);
        setErros(api);
      } else {
        // MSG04 (conflito), sem instrumento vigente, sem data limite etc.
        setErro(data.detail || 'Não foi possível salvar o agendamento.');
      }
    } finally {
      setSalvando(false);
    }
  }

  const nivel = reagendando ? banca.nivel_tcc : tcc?.nivel_tcc;
  const limite = reagendando ? banca.dt_limite_notas : null;

  return (
    <>
      <Modal show={show && !mostrarExterno} onHide={() => !salvando && onHide()} backdrop="static" centered size="lg">
        <Modal.Header closeButton={!salvando}>
          <Modal.Title>{reagendando ? 'Reagendar / Editar Banca' : 'Agendar Nova Banca'}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {erro && <Alert variant="danger">{erro}</Alert>}

          {reagendando ? (
            <Alert variant="light" className="border">
              <strong>{banca.nome_aluno}</strong> — {banca.titulo_tcc}
              <div className="small text-muted">
                {banca.nivel_tcc} · Limite de notas: {formatarData(limite)}
              </div>
            </Alert>
          ) : (
            <>
              <Form.Group className="mb-3" controlId="trabalho">
                <Form.Label>Aluno e trabalho de TCC *</Form.Label>
                <Form.Select value={idTcc} onChange={(e) => { setIdTcc(e.target.value); setInternos([]); setErros({ ...erros, id_tcc: undefined }); }}
                  isInvalid={!!erros.id_tcc}>
                  <option value="">Selecione o aluno e trabalho de TCC</option>
                  {trabalhos.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.nome_aluno} — {t.txt_titulo} ({t.nivel_tcc})
                    </option>
                  ))}
                </Form.Select>
                <Form.Control.Feedback type="invalid">{erros.id_tcc}</Form.Control.Feedback>
                {trabalhos.length === 0 && (
                  <Form.Text muted>Nenhum trabalho com orientador e sem banca agendada nas suas turmas.</Form.Text>
                )}
              </Form.Group>

              <Row className="g-3 mb-3">
                <Col md={8}>
                  <Form.Label>Orientador (presidente da banca)</Form.Label>
                  <Form.Control value={tcc?.orientador?.nome ?? ''} readOnly disabled />
                </Col>
                <Col md={4}>
                  <Form.Label>Nível</Form.Label>
                  <Form.Control value={nivel ?? ''} readOnly disabled />
                </Col>
              </Row>

              <Form.Group className="mb-2" controlId="busca-interno">
                <Form.Label>Examinadores internos</Form.Label>
                <Form.Control
                  placeholder="Pesquisar professor interno por nome ou e-mail..."
                  value={buscaInterno}
                  onChange={(e) => setBuscaInterno(e.target.value)}
                  disabled={!tcc}
                />
                {sugestoes.length > 0 && (
                  <div className="list-group mt-1">
                    {sugestoes.map((d) => (
                      <button type="button" key={d.id} className="list-group-item list-group-item-action"
                        onClick={() => { setInternos([...internos, d]); setBuscaInterno(''); setErros({ ...erros, membros: undefined }); }}>
                        {d.titulacao && `${d.titulacao} `}{d.nome} <small className="text-muted">({d.email})</small>
                      </button>
                    ))}
                  </div>
                )}
              </Form.Group>

              <div className="d-flex flex-wrap gap-2 mb-2">
                {internos.map((d) => (
                  <Badge key={`i${d.id}`} bg="light" text="dark" className="border d-flex align-items-center gap-1 fw-normal">
                    {d.nome} (interno)
                    <CloseButton style={{ fontSize: '0.6rem' }} onClick={() => setInternos(internos.filter((x) => x.id !== d.id))} />
                  </Badge>
                ))}
                {externos.map((e) => (
                  <Badge key={`e${e.id}`} bg="light" text="dark" className="border d-flex align-items-center gap-1 fw-normal">
                    {e.nom_completo} (externo · {e.instituicao_origem})
                    <CloseButton style={{ fontSize: '0.6rem' }} onClick={() => setExternos(externos.filter((x) => x.id !== e.id))} />
                  </Badge>
                ))}
              </div>
              {erros.membros && <div className="invalid-feedback d-block mb-2">{erros.membros}</div>}

              <Button size="sm" variant="outline-primary" className="mb-3" disabled={!tcc} onClick={() => setMostrarExterno(true)}>
                Adicionar Examinador Externo
              </Button>
            </>
          )}

          <Row className="g-3">
            <Col md={4}>
              <Form.Group controlId="dt-defesa">
                <Form.Label>Data da defesa *</Form.Label>
                <Form.Control type="date" value={agenda.dt_defesa} onChange={(e) => alterarAgenda('dt_defesa', e.target.value)}
                  isInvalid={!!erros.dt_defesa} />
                <Form.Control.Feedback type="invalid">{erros.dt_defesa}</Form.Control.Feedback>
              </Form.Group>
            </Col>
            <Col md={4}>
              <Form.Group controlId="hr-inicio">
                <Form.Label>Início *</Form.Label>
                <Form.Control type="time" value={agenda.hr_inicio} onChange={(e) => alterarAgenda('hr_inicio', e.target.value)}
                  isInvalid={!!erros.hr_inicio} />
                <Form.Control.Feedback type="invalid">{erros.hr_inicio}</Form.Control.Feedback>
              </Form.Group>
            </Col>
            <Col md={4}>
              <Form.Group controlId="hr-fim">
                <Form.Label>Término *</Form.Label>
                <Form.Control type="time" value={agenda.hr_fim} onChange={(e) => alterarAgenda('hr_fim', e.target.value)}
                  isInvalid={!!erros.hr_fim} />
                <Form.Control.Feedback type="invalid">{erros.hr_fim}</Form.Control.Feedback>
              </Form.Group>
            </Col>
            <Col md={12}>
              <Form.Group controlId="local">
                <Form.Label>Local/Sala ou link virtual *</Form.Label>
                <Form.Control maxLength={200} placeholder="Ex: Auditório EST, Lab 04 ou link Google Meet"
                  value={agenda.txt_local_link} onChange={(e) => alterarAgenda('txt_local_link', e.target.value)}
                  isInvalid={!!erros.txt_local_link} />
                <Form.Control.Feedback type="invalid">{erros.txt_local_link}</Form.Control.Feedback>
              </Form.Group>
            </Col>
          </Row>

          {nivel === 'TCC2' && (
            <Form.Text muted>TCC2: a defesa precisa ocorrer no mínimo 15 dias antes do encerramento de notas.</Form.Text>
          )}
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={onHide} disabled={salvando}>Cancelar</Button>
          <Button onClick={confirmar} disabled={salvando}>
            {salvando ? 'Salvando...' : reagendando ? 'Salvar Alterações' : 'Confirmar Agendamento'}
          </Button>
        </Modal.Footer>
      </Modal>

      <ExaminadorExternoModal
        show={show && mostrarExterno}
        onHide={() => setMostrarExterno(false)}
        onIncluir={(externo) => {
          if (!externos.some((e) => e.id === externo.id)) setExternos([...externos, externo]);
          setErros({ ...erros, membros: undefined });
          setMostrarExterno(false);
        }}
      />
    </>
  );
}
