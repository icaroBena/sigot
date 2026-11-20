import { Fragment, useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Container, Modal, Spinner, Table } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';

import { instrumentosApi } from '../../api/instrumentos';
import { MSG } from '../../messages';
import type { Instrumento } from '../../types/instrumento';
import InstrumentoFormModal from './InstrumentoFormModal';

// UC_007: "Configurações de Banca > Instrumentos e Critérios de Avaliação".
const MODALIDADE: Record<string, string> = { MONOGRAFIA: 'Monografia', ARTIGO: 'Artigo', AMBAS: 'Ambas' };

function decimal(valor: string) {
  return Number(valor).toFixed(2).replace('.', ',');
}

export default function InstrumentosPage() {
  const navigate = useNavigate();

  const [instrumentos, setInstrumentos] = useState<Instrumento[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [aberto, setAberto] = useState<number | null>(null);

  const [mostrarForm, setMostrarForm] = useState(false);
  const [edicao, setEdicao] = useState<Instrumento | null>(null);
  const [inativar, setInativar] = useState<Instrumento | null>(null);
  const [inativando, setInativando] = useState(false);

  async function carregar() {
    try {
      setErro('');
      setInstrumentos(await instrumentosApi.listar());
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar os instrumentos.');
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    carregar();
  }, []);

  async function confirmarInativacao() {
    if (!inativar) return;
    try {
      setInativando(true);
      const resposta = await instrumentosApi.inativar(inativar.id);
      setInativar(null);
      setSucesso(resposta.mensagem);
      carregar();
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'Não foi possível inativar o instrumento.');
      setInativar(null);
    } finally {
      setInativando(false);
    }
  }

  return (
    <Container className="mt-4 mb-5">
      <div className="d-flex flex-wrap gap-2 justify-content-between align-items-center mb-4">
        <div>
          <h3>Instrumentos e Critérios de Avaliação</h3>
          <p className="text-muted mb-0">Planilhas/rubricas usadas pelas bancas examinadoras.</p>
        </div>
        <div className="d-flex gap-2">
          <Button variant="outline-secondary" onClick={() => navigate('/')}>Voltar</Button>
          <Button variant="success" onClick={() => { setEdicao(null); setMostrarForm(true); }}>
            Novo Instrumento de Avaliação
          </Button>
        </div>
      </div>

      {erro && <Alert variant="danger" dismissible onClose={() => setErro('')}>{erro}</Alert>}
      {sucesso && <Alert variant="success" dismissible onClose={() => setSucesso('')}>{sucesso}</Alert>}

      <Card>
        <Card.Body>
          {carregando ? (
            <div className="text-center my-4"><Spinner animation="border" /></div>
          ) : instrumentos.length === 0 ? (
            <Alert variant="info" className="mb-0">Nenhum instrumento cadastrado.</Alert>
          ) : (
            <Table responsive hover className="align-middle mb-0">
              <thead>
                <tr>
                  <th>Instrumento</th>
                  <th>Nível</th>
                  <th>Modalidade</th>
                  <th>Versão</th>
                  <th>Status</th>
                  <th>Critérios</th>
                  <th>Ações</th>
                </tr>
              </thead>
              <tbody>
                {instrumentos.map((inst) => (
                  <Fragment key={inst.id}>
                    <tr>
                      <td>{inst.nom_instrumento}</td>
                      <td>{inst.ind_nivel_tcc === 'AMBOS' ? 'Ambos' : inst.ind_nivel_tcc}</td>
                      <td>{MODALIDADE[inst.tp_modalidade]}</td>
                      <td>v{inst.nr_versao}</td>
                      <td>
                        <Badge bg={inst.ind_vigente ? 'success' : 'secondary'}>
                          {inst.ind_vigente ? 'Vigente' : 'Histórico'}
                        </Badge>
                      </td>
                      <td>
                        <Button size="sm" variant="link" className="p-0"
                          onClick={() => setAberto(aberto === inst.id ? null : inst.id)}>
                          {inst.criterios.length} critério(s) {aberto === inst.id ? '▲' : '▼'}
                        </Button>
                      </td>
                      <td className="text-nowrap">
                        <Button size="sm" variant="outline-primary" className="me-1"
                          onClick={() => { setEdicao(inst); setMostrarForm(true); }}>
                          Editar Critérios
                        </Button>
                        <Button size="sm" variant="outline-danger" onClick={() => setInativar(inst)}>
                          Inativar
                        </Button>
                      </td>
                    </tr>
                    {aberto === inst.id && (
                      <tr>
                        <td colSpan={7} className="bg-body-tertiary">
                          <Table size="sm" className="mb-0">
                            <thead>
                              <tr>
                                <th>Critério</th>
                                <th>Descrição</th>
                                <th className="text-end">Peso</th>
                                <th className="text-end">Nota máx.</th>
                              </tr>
                            </thead>
                            <tbody>
                              {inst.criterios.map((c) => (
                                <tr key={c.id}>
                                  <td>{c.nom_criterio}</td>
                                  <td>{c.des_criterio}</td>
                                  <td className="text-end">{decimal(c.vl_peso)}</td>
                                  <td className="text-end">{decimal(c.vl_nota_max)}</td>
                                </tr>
                              ))}
                              <tr>
                                <td colSpan={2} className="text-end"><strong>Totais</strong></td>
                                <td className="text-end"><strong>{decimal(inst.soma_pesos)}</strong></td>
                                <td className="text-end"><strong>{decimal(inst.soma_notas)}</strong></td>
                              </tr>
                            </tbody>
                          </Table>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
            </Table>
          )}
        </Card.Body>
      </Card>

      <InstrumentoFormModal
        show={mostrarForm}
        instrumento={edicao}
        onHide={() => setMostrarForm(false)}
        onSalvo={(resposta) => {
          setMostrarForm(false);
          setSucesso(
            resposta.nova_versao
              ? `${resposta.mensagem} Uma nova versão foi criada; a anterior foi preservada no histórico.`
              : resposta.mensagem,
          );
          carregar();
        }}
      />

      <Modal show={inativar !== null} onHide={() => !inativando && setInativar(null)} backdrop="static" centered>
        <Modal.Header closeButton={!inativando}>
          <Modal.Title>Inativar Instrumento</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <p className="mb-1"><strong>{inativar?.nom_instrumento}</strong></p>
          <p className="mb-0">{MSG.instrumento.M03}</p>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setInativar(null)} disabled={inativando}>Cancelar</Button>
          <Button variant="danger" onClick={confirmarInativacao} disabled={inativando}>
            {inativando ? 'Inativando...' : 'Confirmar inativação'}
          </Button>
        </Modal.Footer>
      </Modal>
    </Container>
  );
}
