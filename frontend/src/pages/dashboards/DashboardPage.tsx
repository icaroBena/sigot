import { useEffect, useState } from 'react';
import { Alert, Badge, Button, ButtonGroup, Card, Col, Container, Form, Row, Spinner, Tab, Table, Tabs } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';

import { useAuth } from '../../auth/AuthContext';
import { dashboardsApi, type DadosRelatorio, type Grafico, type ResumoDashboard } from '../../api/dashboards';
import { turmasApi } from '../../api/turmas';
import type { Curso } from '../../types/auth';
import type { Docente } from '../../types/turma';

// UC_010: dashboards por perfil (RN01) e os 5 relatórios gerenciais (FA01).
const RELATORIOS = [
  { tipo: 1, nome: '01 — Matriculados × defesas por período' },
  { tipo: 2, nome: '02 — Defesas por curso de origem' },
  { tipo: 3, nome: '03 — Monografias × Artigos' },
  { tipo: 4, nome: '04 — Orientandos por docente (TCC1/TCC2)' },
  { tipo: 5, nome: '05 — Histórico de participação em bancas' },
];

function Barras({ grafico }: { grafico: Grafico }) {
  const maximo = Math.max(1, ...grafico.itens.map((i) => i.valor));
  return (
    <Card className="h-100">
      <Card.Body>
        <Card.Title as="h6">{grafico.titulo}</Card.Title>
        {grafico.itens.length === 0 && <p className="text-muted small mb-0">Sem dados.</p>}
        {grafico.itens.map((item) => (
          <div key={item.rotulo} className="mb-2" title={`${item.rotulo}: ${item.valor}`}>
            <div className="d-flex justify-content-between small">
              <span>{item.rotulo}</span>
              <strong>{item.valor}</strong>
            </div>
            <div className="bg-body-secondary rounded" style={{ height: 10 }}>
              <div
                className={`bg-${item.cor ?? 'primary'} rounded`}
                style={{ height: 10, width: `${(item.valor / maximo) * 100}%`, transition: 'width .3s' }}
              />
            </div>
          </div>
        ))}
      </Card.Body>
    </Card>
  );
}

export default function DashboardPage() {
  const navigate = useNavigate();
  const { usuario, temPerfil } = useAuth();
  const gestor = temPerfil('PROFESSOR_DISCIPLINA') || temPerfil('COORDENADOR_CURSO');

  const [resumo, setResumo] = useState<ResumoDashboard | null>(null);
  const [visao, setVisao] = useState('');
  const [periodo, setPeriodo] = useState('');
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');

  const [cursos, setCursos] = useState<Curso[]>([]);
  const [docentes, setDocentes] = useState<Docente[]>([]);
  const [tipo, setTipo] = useState(gestor ? 1 : 5);
  const [filtroPeriodo, setFiltroPeriodo] = useState('');
  const [idCurso, setIdCurso] = useState('');
  const [idDocente, setIdDocente] = useState('');
  const [anoInicial, setAnoInicial] = useState('');
  const [relatorio, setRelatorio] = useState<DadosRelatorio | null>(null);
  const [msgRelatorio, setMsgRelatorio] = useState('');
  const [exportando, setExportando] = useState(false);

  async function carregar(v = visao, p = periodo) {
    try {
      setCarregando(true);
      setErro('');
      const [ano, per] = p ? p.split('/') : [undefined, undefined];
      const dados = await dashboardsApi.resumo({ visao: v || undefined, ano, periodo: per });
      setResumo(dados);
      setVisao(dados.visao);
      setPeriodo(`${dados.ano_letivo}/${dados.periodo_letivo}`);
    } catch (e: any) {
      setErro(e.response?.data?.detail || 'Não foi possível carregar o painel.');
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    carregar();
    turmasApi.cursos().then(setCursos).catch(() => setCursos([]));
    if (gestor) turmasApi.docentes().then(setDocentes).catch(() => setDocentes([]));
  }, []);

  function filtrosRelatorio() {
    const [ano, per] = filtroPeriodo ? filtroPeriodo.split('/') : [undefined, undefined];
    return {
      tipo, ano, periodo: per,
      id_curso: idCurso || undefined,
      id_docente: tipo === 5 ? (idDocente || usuario?.id) : undefined,
      ano_inicial: tipo === 5 ? anoInicial || undefined : undefined,
    };
  }

  async function visualizar() {
    try {
      setMsgRelatorio('');
      setRelatorio(await dashboardsApi.relatorio(filtrosRelatorio()));
    } catch (e: any) {
      setRelatorio(null);
      setMsgRelatorio(e.response?.data?.detail || 'Não foi possível gerar o relatório.');
    }
  }

  async function exportar(formato: 'pdf' | 'csv') {
    try {
      setExportando(true);
      await dashboardsApi.exportar({ ...filtrosRelatorio(), formato });
      setMsgRelatorio('Relatório gerencial gerado com sucesso! O download foi iniciado.'); // MSG01
    } catch (e: any) {
      let detalhe = 'Não foi possível exportar.';
      const corpo = e.response?.data;
      if (corpo instanceof Blob) {
        try { detalhe = JSON.parse(await corpo.text()).detail ?? detalhe; } catch { /* mantém */ }
      }
      setMsgRelatorio(detalhe);
    } finally {
      setExportando(false);
    }
  }

  return (
    <Container className="mt-4 mb-5">
      <div className="d-flex flex-wrap gap-2 justify-content-between align-items-center mb-3">
        <h3 className="mb-0">Painel de Indicadores</h3>
        <Button variant="outline-secondary" onClick={() => navigate('/')}>Voltar</Button>
      </div>

      {erro && <Alert variant="danger">{erro}</Alert>}

      <Tabs defaultActiveKey="painel" className="mb-3">
        <Tab eventKey="painel" title="Dashboard">
          {resumo && (
            <div className="d-flex flex-wrap gap-2 mb-3">
              {/* RN01: alternância de visão para quem acumula papéis */}
              {resumo.visoes.length > 1 && (
                <ButtonGroup>
                  {resumo.visoes.map((v) => (
                    <Button key={v.codigo} size="sm" variant={v.codigo === visao ? 'primary' : 'outline-primary'}
                      onClick={() => carregar(v.codigo, periodo)}>
                      {v.nome}
                    </Button>
                  ))}
                </ButtonGroup>
              )}
              <Form.Select size="sm" style={{ maxWidth: '12rem' }} value={periodo}
                onChange={(e) => carregar(visao, e.target.value)}>
                {!resumo.periodos.some((p) => p.rotulo === periodo) && <option value={periodo}>{periodo}</option>}
                {resumo.periodos.map((p) => <option key={p.rotulo} value={p.rotulo}>{p.rotulo}</option>)}
              </Form.Select>
            </div>
          )}

          {carregando && !resumo ? (
            <div className="text-center my-5"><Spinner animation="border" /></div>
          ) : resumo && (
            <>
              <Row className="g-3 mb-3">
                {resumo.kpis.map((k) => (
                  <Col key={k.codigo} xs={6} lg={3}>
                    <Card className={`h-100 ${k.alerta ? 'border-danger' : ''}`}>
                      <Card.Body>
                        <div className="small text-muted">{k.rotulo}</div>
                        <div className={`fs-3 fw-semibold ${k.alerta ? 'text-danger' : ''}`}>
                          {String(k.valor).replace('.', ',')}{k.unidade}
                        </div>
                        {k.detalhe && <div className="small text-muted">{k.detalhe}</div>}
                      </Card.Body>
                    </Card>
                  </Col>
                ))}
              </Row>

              <Row className="g-3 mb-3">
                {resumo.graficos.map((g) => (
                  <Col key={g.titulo} md={6}><Barras grafico={g} /></Col>
                ))}
              </Row>

              {resumo.alertas_sobrecarga && resumo.alertas_sobrecarga.length > 0 && (
                <Alert variant="warning">
                  <strong>Docentes acima do limite ideal:</strong>{' '}
                  {resumo.alertas_sobrecarga.map((a) => `${a.nome_docente} (${a.qtd_orientandos}/${a.limite})`).join(', ')}
                </Alert>
              )}

              {resumo.proximas_bancas && (
                <Card>
                  <Card.Body>
                    <Card.Title as="h6">Próximas bancas</Card.Title>
                    {resumo.proximas_bancas.length === 0 ? <p className="text-muted small mb-0">Nenhuma banca agendada.</p> : (
                      <Table size="sm" responsive className="mb-0">
                        <tbody>
                          {resumo.proximas_bancas.map((b) => (
                            <tr key={b.id}>
                              <td className="text-nowrap">{b.dt_defesa.split('-').reverse().join('/')} {b.hr_inicio.slice(0, 5)}</td>
                              <td>{b.aluno}</td>
                              <td className="small">{b.titulo}</td>
                              <td className="small">{b.local}</td>
                            </tr>
                          ))}
                        </tbody>
                      </Table>
                    )}
                  </Card.Body>
                </Card>
              )}
            </>
          )}
        </Tab>

        <Tab eventKey="relatorios" title="Relatórios Gerenciais e Estatísticos">
          <Card className="mb-3">
            <Card.Body>
              <Row className="g-2 align-items-end">
                <Col md={4}>
                  <Form.Label>Relatório</Form.Label>
                  <Form.Select value={tipo} onChange={(e) => { setTipo(Number(e.target.value)); setRelatorio(null); setMsgRelatorio(''); }}>
                    {RELATORIOS.filter((r) => gestor || r.tipo === 5).map((r) => <option key={r.tipo} value={r.tipo}>{r.nome}</option>)}
                  </Form.Select>
                </Col>
                <Col md={2}>
                  <Form.Label>Período</Form.Label>
                  <Form.Select value={filtroPeriodo} onChange={(e) => setFiltroPeriodo(e.target.value)}>
                    <option value="">Todos</option>
                    {resumo?.periodos.map((p) => <option key={p.rotulo} value={p.rotulo}>{p.rotulo}</option>)}
                  </Form.Select>
                </Col>
                {tipo !== 5 ? (
                  <Col md={2}>
                    <Form.Label>Curso</Form.Label>
                    <Form.Select value={idCurso} onChange={(e) => setIdCurso(e.target.value)}>
                      <option value="">Todos</option>
                      {cursos.map((c) => <option key={c.id} value={c.id}>{c.sigla}</option>)}
                    </Form.Select>
                  </Col>
                ) : (
                  <>
                    {gestor && (
                      <Col md={2}>
                        <Form.Label>Docente</Form.Label>
                        <Form.Select value={idDocente} onChange={(e) => setIdDocente(e.target.value)}>
                          <option value="">Eu mesmo</option>
                          {docentes.map((d) => <option key={d.id} value={d.id}>{d.nome}</option>)}
                        </Form.Select>
                      </Col>
                    )}
                    <Col md={2}>
                      <Form.Label>Desde o ano</Form.Label>
                      <Form.Control inputMode="numeric" maxLength={4} placeholder="AAAA" value={anoInicial}
                        onChange={(e) => setAnoInicial(e.target.value.replace(/\D/g, ''))} />
                    </Col>
                  </>
                )}
                <Col md={2}>
                  <Button className="w-100" onClick={visualizar}>Visualizar</Button>
                </Col>
              </Row>
            </Card.Body>
          </Card>

          {msgRelatorio && <Alert variant={msgRelatorio.startsWith('Relatório gerencial') ? 'success' : 'info'}>{msgRelatorio}</Alert>}

          {relatorio && (
            <Card>
              <Card.Body>
                <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                  <Card.Title as="h6" className="mb-0">{relatorio.titulo}</Card.Title>
                  <div className="d-flex gap-2">
                    {/* FE01: sem registros, a exportação fica desabilitada */}
                    <Button size="sm" variant="outline-danger" disabled={!relatorio.linhas.length || exportando} onClick={() => exportar('pdf')}>
                      Exportar PDF
                    </Button>
                    <Button size="sm" variant="outline-success" disabled={!relatorio.linhas.length || exportando} onClick={() => exportar('csv')}>
                      Exportar Planilha (CSV/Excel)
                    </Button>
                  </div>
                </div>
                {relatorio.linhas.length === 0 ? (
                  <Alert variant="info" className="mb-0">{relatorio.mensagem}</Alert>
                ) : (
                  <Table size="sm" responsive striped className="mb-0">
                    <thead><tr>{relatorio.colunas.map((c) => <th key={c}>{c}</th>)}</tr></thead>
                    <tbody>
                      {relatorio.linhas.map((l, i) => (
                        <tr key={i}>
                          {l.map((v, j) => (
                            <td key={j}>{v === 'SIM' ? <Badge bg="warning" text="dark">SIM</Badge> : v}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </Table>
                )}
              </Card.Body>
            </Card>
          )}
        </Tab>
      </Tabs>
    </Container>
  );
}
