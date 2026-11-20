import { useEffect, useState } from 'react';
import { Alert, Button, Col, Form, ListGroup, Modal, Row } from 'react-bootstrap';

import { bancasApi } from '../../api/bancas';
import type { AvaliadorExterno, Titulacao } from '../../types/banca';

// UC_008 FA01: "Adicionar Examinador Externo" (RN04 / FE03).
interface Props {
  show: boolean;
  onHide: () => void;
  onIncluir: (externo: AvaliadorExterno) => void;
}

const VAZIO = { nom_completo: '', email_externo: '', titulacao: '' as '' | Titulacao, instituicao_origem: '' };

export default function ExaminadorExternoModal({ show, onHide, onIncluir }: Props) {
  const [form, setForm] = useState(VAZIO);
  const [erros, setErros] = useState<Record<string, string>>({});
  const [erro, setErro] = useState('');
  const [salvando, setSalvando] = useState(false);
  const [busca, setBusca] = useState('');
  const [encontrados, setEncontrados] = useState<AvaliadorExterno[]>([]);

  useEffect(() => {
    if (!show) return;
    setForm(VAZIO);
    setErros({});
    setErro('');
    setBusca('');
    setEncontrados([]);
  }, [show]);

  useEffect(() => {
    if (!show || busca.trim().length < 2) {
      setEncontrados([]);
      return;
    }
    const t = setTimeout(() => {
      bancasApi.buscarExternos(busca.trim()).then(setEncontrados).catch(() => setEncontrados([]));
    }, 300);
    return () => clearTimeout(t);
  }, [busca, show]);

  async function incluir() {
    const locais: Record<string, string> = {};
    if (!form.nom_completo.trim()) locais.nom_completo = 'Informe o nome completo.';
    if (!/^\S+@\S+\.\S+$/.test(form.email_externo.trim())) locais.email_externo = 'Informe um e-mail válido.';
    if (!form.titulacao) locais.titulacao = 'Selecione a titulação.';
    if (!form.instituicao_origem.trim()) locais.instituicao_origem = 'Informe a instituição de origem.';
    if (Object.keys(locais).length) {
      setErros(locais);
      return;
    }

    try {
      setSalvando(true);
      setErro('');
      const externo = await bancasApi.cadastrarExterno({
        nom_completo: form.nom_completo.trim(),
        email_externo: form.email_externo.trim(),
        titulacao: form.titulacao as Titulacao,
        instituicao_origem: form.instituicao_origem.trim(),
      });
      onIncluir(externo);
    } catch (error: any) {
      const data = error.response?.data ?? {};
      if (error.response?.status === 400) {
        const api: Record<string, string> = {};
        for (const [campo, msgs] of Object.entries(data)) api[campo] = Array.isArray(msgs) ? String(msgs[0]) : String(msgs);
        setErros(api);
      } else {
        setErro(data.detail || 'Não foi possível cadastrar o examinador externo.');
      }
    } finally {
      setSalvando(false);
    }
  }

  function campo(nome: keyof typeof VAZIO, valor: string) {
    setForm({ ...form, [nome]: valor });
    setErros({ ...erros, [nome]: '' });
  }

  return (
    <Modal show={show} onHide={() => !salvando && onHide()} centered>
      <Modal.Header closeButton={!salvando}>
        <Modal.Title>Adicionar Examinador Externo</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        {erro && <Alert variant="danger">{erro}</Alert>}

        <Form.Group className="mb-3" controlId="busca-externo">
          <Form.Label>Já cadastrado? Pesquise por nome ou e-mail</Form.Label>
          <Form.Control value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Ex.: maria@ufam.edu.br" />
          {encontrados.length > 0 && (
            <ListGroup className="mt-2">
              {encontrados.map((e) => (
                <ListGroup.Item key={e.id} action onClick={() => onIncluir(e)}>
                  <strong>{e.nom_completo}</strong> <small className="text-muted">({e.email_externo} · {e.instituicao_origem})</small>
                </ListGroup.Item>
              ))}
            </ListGroup>
          )}
        </Form.Group>

        <hr />

        <Row className="g-2">
          <Col md={12}>
            <Form.Group controlId="nome-externo">
              <Form.Label>Nome completo *</Form.Label>
              <Form.Control maxLength={120} placeholder="Nome completo do avaliador externo"
                value={form.nom_completo} onChange={(e) => campo('nom_completo', e.target.value)}
                isInvalid={!!erros.nom_completo} />
              <Form.Control.Feedback type="invalid">{erros.nom_completo}</Form.Control.Feedback>
            </Form.Group>
          </Col>
          <Col md={12}>
            <Form.Group controlId="email-externo">
              <Form.Label>E-mail *</Form.Label>
              <Form.Control type="email" maxLength={120}
                value={form.email_externo} onChange={(e) => campo('email_externo', e.target.value)}
                isInvalid={!!erros.email_externo} />
              <Form.Control.Feedback type="invalid">{erros.email_externo}</Form.Control.Feedback>
            </Form.Group>
          </Col>
          <Col md={5}>
            <Form.Group controlId="titulacao-externo">
              <Form.Label>Titulação *</Form.Label>
              <Form.Select value={form.titulacao} onChange={(e) => campo('titulacao', e.target.value)}
                isInvalid={!!erros.titulacao}>
                <option value="">Selecione a titulação</option>
                <option value="ESPECIALISTA">Especialista</option>
                <option value="MESTRE">Mestre</option>
                <option value="DOUTOR">Doutor</option>
              </Form.Select>
              <Form.Control.Feedback type="invalid">{erros.titulacao}</Form.Control.Feedback>
            </Form.Group>
          </Col>
          <Col md={7}>
            <Form.Group controlId="instituicao-externo">
              <Form.Label>Instituição de origem *</Form.Label>
              <Form.Control maxLength={100}
                value={form.instituicao_origem} onChange={(e) => campo('instituicao_origem', e.target.value)}
                isInvalid={!!erros.instituicao_origem} />
              <Form.Control.Feedback type="invalid">{erros.instituicao_origem}</Form.Control.Feedback>
            </Form.Group>
          </Col>
        </Row>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={onHide} disabled={salvando}>Cancelar</Button>
        <Button onClick={incluir} disabled={salvando}>{salvando ? 'Incluindo...' : 'Incluir na Banca'}</Button>
      </Modal.Footer>
    </Modal>
  );
}
