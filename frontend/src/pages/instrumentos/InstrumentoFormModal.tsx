import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Col, Form, Modal, Row, Table } from 'react-bootstrap';

import { instrumentosApi } from '../../api/instrumentos';
import { MSG } from '../../messages';
import type {
  Criterio,
  Instrumento,
  InstrumentoPayload,
  ModalidadeInstrumento,
  NivelInstrumento,
  RespostaInstrumento,
} from '../../types/instrumento';

// UC_007 - FA1 (Novo Instrumento) e FA2 (Editar Critérios): formulário mestre-detalhe.
interface Props {
  show: boolean;
  instrumento: Instrumento | null;
  onHide: () => void;
  onSalvo: (resposta: RespostaInstrumento) => void;
}

const CRITERIO_VAZIO: Criterio = { nom_criterio: '', des_criterio: '', vl_peso: '', vl_nota_max: '' };

// Soma em centésimos inteiros (evita erro de ponto flutuante).
function centesimos(valor: string) {
  const numero = Number(String(valor).replace(',', '.'));
  return Number.isFinite(numero) ? Math.round(numero * 100) : NaN;
}

function formatar(cent: number) {
  return Number.isNaN(cent) ? '—' : (cent / 100).toFixed(2).replace('.', ',');
}

export default function InstrumentoFormModal({ show, instrumento, onHide, onSalvo }: Props) {
  const editando = instrumento !== null;

  const [nome, setNome] = useState('');
  const [nivel, setNivel] = useState<NivelInstrumento | ''>('');
  const [modalidade, setModalidade] = useState<ModalidadeInstrumento | ''>('');
  const [vigente, setVigente] = useState(true);
  const [criterios, setCriterios] = useState<Criterio[]>([]);
  const [ts, setTs] = useState<string | undefined>();

  const [erro, setErro] = useState('');
  const [aviso, setAviso] = useState('');
  const [salvando, setSalvando] = useState(false);

  function preencher(inst: Instrumento | null) {
    setNome(inst?.nom_instrumento ?? '');
    setNivel(inst?.ind_nivel_tcc ?? '');
    setModalidade(inst?.tp_modalidade ?? '');
    setVigente(inst?.ind_vigente ?? true);
    setCriterios(
      inst?.criterios.map((c) => ({ ...c })) ?? [{ ...CRITERIO_VAZIO }],
    );
    setTs(inst?.ts_modificacao);
  }

  useEffect(() => {
    if (!show) return;
    preencher(instrumento);
    setErro('');
    setAviso('');
  }, [show, instrumento]);

  function alterarCriterio(indice: number, campo: keyof Criterio, valor: string) {
    setCriterios((lista) => lista.map((c, i) => (i === indice ? { ...c, [campo]: valor } : c)));
  }

  const somaNotas = criterios.reduce((s, c) => s + centesimos(c.vl_nota_max), 0);
  const somaPesos = criterios.reduce((s, c) => s + centesimos(c.vl_peso), 0);
  const escalaValida = somaNotas === 1000 || somaPesos === 10000; // RN01

  async function salvar(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErro('');
    setAviso('');

    if (!nome.trim() || !nivel || !modalidade) {
      setErro('Informe o nome, o nível aplicável e a modalidade do instrumento.');
      return;
    }
    if (criterios.length === 0) {
      setErro(MSG.instrumento.M06); // FE02
      return;
    }
    if (criterios.some((c) => !c.nom_criterio.trim() || !c.des_criterio.trim() || !c.vl_peso || !c.vl_nota_max)) {
      setErro('Preencha nome, descrição, peso e nota máxima de todos os critérios.');
      return;
    }
    if (!escalaValida) {
      setErro(MSG.instrumento.M05); // FE01
      return;
    }

    const dados: InstrumentoPayload = {
      nom_instrumento: nome.trim(),
      ind_nivel_tcc: nivel,
      tp_modalidade: modalidade,
      ind_vigente: vigente,
      criterios: criterios.map((c) => ({
        nom_criterio: c.nom_criterio.trim(),
        des_criterio: c.des_criterio.trim(),
        vl_peso: String(c.vl_peso).replace(',', '.'),
        vl_nota_max: String(c.vl_nota_max).replace(',', '.'),
      })),
    };

    try {
      setSalvando(true);
      const resposta = editando
        ? await instrumentosApi.atualizar(instrumento.id, { ...dados, ts_modificacao: ts })
        : await instrumentosApi.criar(dados);
      onSalvo(resposta);
    } catch (error: any) {
      const status = error.response?.status;
      const data = error.response?.data ?? {};

      if (status === 409 && editando) {
        // FE03: M07 e recarrega.
        try {
          preencher(await instrumentosApi.obter(instrumento.id));
        } catch {
          // mantém o formulário
        }
        setAviso(data.detail);
      } else if (status === 400 && data.criterios) {
        setErro('Há valores inválidos nos critérios (peso de 0,01 a 100; nota máxima de 0,01 a 10).');
      } else {
        const primeiro = typeof data === 'object' ? Object.values(data)[0] : null;
        setErro(data.detail || (Array.isArray(primeiro) ? String(primeiro[0]) : 'Não foi possível salvar o instrumento.'));
      }
    } finally {
      setSalvando(false);
    }
  }

  return (
    <Modal show={show} onHide={() => !salvando && onHide()} backdrop="static" centered size="xl">
      <Form noValidate onSubmit={salvar}>
        <Modal.Header closeButton={!salvando}>
          <Modal.Title>{editando ? 'Editar Critérios' : 'Novo Instrumento de Avaliação'}</Modal.Title>
        </Modal.Header>

        <Modal.Body>
          {erro && <Alert variant="danger">{erro}</Alert>}
          {aviso && <Alert variant="warning">{aviso}</Alert>}

          <Row className="g-3 mb-3">
            <Col md={6}>
              <Form.Group controlId="nome-instrumento">
                <Form.Label>Nome do instrumento *</Form.Label>
                <Form.Control maxLength={100} value={nome} onChange={(e) => setNome(e.target.value)} />
              </Form.Group>
            </Col>
            <Col md={3}>
              <Form.Group controlId="nivel-instrumento">
                <Form.Label>Nível aplicável *</Form.Label>
                <Form.Select value={nivel} onChange={(e) => setNivel(e.target.value as NivelInstrumento)}>
                  <option value="">Selecione...</option>
                  <option value="TCC1">TCC1</option>
                  <option value="TCC2">TCC2</option>
                  <option value="AMBOS">Ambos</option>
                </Form.Select>
              </Form.Group>
            </Col>
            <Col md={3}>
              <Form.Group controlId="modalidade-instrumento">
                <Form.Label>Modalidade *</Form.Label>
                <Form.Select value={modalidade} onChange={(e) => setModalidade(e.target.value as ModalidadeInstrumento)}>
                  <option value="">Selecione...</option>
                  <option value="MONOGRAFIA">Monografia</option>
                  <option value="ARTIGO">Artigo</option>
                  <option value="AMBAS">Ambas</option>
                </Form.Select>
              </Form.Group>
            </Col>
          </Row>

          <div className="d-flex justify-content-between align-items-center mb-2">
            <strong>Critérios da rubrica</strong>
            <Button size="sm" variant="outline-primary" onClick={() => setCriterios([...criterios, { ...CRITERIO_VAZIO }])}>
              Adicionar critério
            </Button>
          </div>

          <div className="table-responsive">
            <Table size="sm" className="align-middle">
              <thead>
                <tr>
                  <th style={{ minWidth: 160 }}>Critério *</th>
                  <th style={{ minWidth: 220 }}>Descrição *</th>
                  <th style={{ width: 110 }}>Peso *</th>
                  <th style={{ width: 120 }}>Nota máx. *</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {criterios.map((c, i) => (
                  <tr key={i}>
                    <td>
                      <Form.Control size="sm" maxLength={100} value={c.nom_criterio}
                        onChange={(e) => alterarCriterio(i, 'nom_criterio', e.target.value)} />
                    </td>
                    <td>
                      <Form.Control size="sm" maxLength={300} value={c.des_criterio}
                        onChange={(e) => alterarCriterio(i, 'des_criterio', e.target.value)} />
                    </td>
                    <td>
                      <Form.Control size="sm" inputMode="decimal" placeholder="0,00" value={c.vl_peso}
                        onChange={(e) => alterarCriterio(i, 'vl_peso', e.target.value)} />
                    </td>
                    <td>
                      <Form.Control size="sm" inputMode="decimal" placeholder="0,00" value={c.vl_nota_max}
                        onChange={(e) => alterarCriterio(i, 'vl_nota_max', e.target.value)} />
                    </td>
                    <td>
                      <Button size="sm" variant="outline-danger" aria-label="Remover critério"
                        onClick={() => setCriterios(criterios.filter((_, j) => j !== i))}>
                        ×
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr>
                  <td colSpan={2} className="text-end"><strong>Totais</strong></td>
                  <td><strong>{formatar(somaPesos)}</strong></td>
                  <td><strong>{formatar(somaNotas)}</strong></td>
                  <td></td>
                </tr>
              </tfoot>
            </Table>
          </div>

          <div className="d-flex flex-wrap gap-3 align-items-center">
            <Badge bg={escalaValida ? 'success' : 'secondary'}>
              {escalaValida ? 'Escala válida' : 'As notas máximas devem somar 10,00 ou os pesos 100'}
            </Badge>
            <Form.Check
              type="switch"
              id="vigente"
              label="Definir como Vigente"
              checked={vigente}
              onChange={(e) => setVigente(e.target.checked)}
            />
          </div>
          {vigente && (
            <Form.Text muted>
              O instrumento vigente do mesmo nível e modalidade passará para o histórico.
            </Form.Text>
          )}
        </Modal.Body>

        <Modal.Footer>
          <Button variant="secondary" onClick={onHide} disabled={salvando}>
            Cancelar
          </Button>
          <Button type="submit" disabled={salvando}>
            {salvando ? 'Salvando...' : editando ? 'Salvar Alterações' : 'Salvar Instrumento'}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
