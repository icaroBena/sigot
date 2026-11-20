import { useEffect, useState } from 'react';
import {
  Alert,
  Badge,
  Button,
  Card,
  Col,
  Container,
  Form,
  Modal,
  Pagination,
  Row,
  Spinner,
  Table,
} from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';

import { useAuth } from '../../auth/AuthContext';
import { turmasApi } from '../../api/turmas';
import { MSG } from '../../messages';
import type { Curso } from '../../types/auth';
import type { Docente, FiltrosTurma, Turma } from '../../types/turma';
import TurmaFormModal from './TurmaFormModal';

const TAMANHO_PAGINA = 20; // PAGE_SIZE do backend

const FILTROS_VAZIOS: FiltrosTurma = {
  ano_letivo: '',
  periodo_letivo: '',
  id_curso: '',
  ind_nivel_tcc: '',
};

// UC_001 - Manter Turmas de TCC (tela "Gestão de Turmas").
export default function TurmasPage() {
  const navigate = useNavigate();
  const { usuario } = useAuth();

  const [turmas, setTurmas] = useState<Turma[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [filtros, setFiltros] = useState<FiltrosTurma>(FILTROS_VAZIOS);
  const [filtrosAplicados, setFiltrosAplicados] = useState<FiltrosTurma>(FILTROS_VAZIOS);

  const [cursos, setCursos] = useState<Curso[]>([]);
  const [docentes, setDocentes] = useState<Docente[]>([]);

  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [copiado, setCopiado] = useState<number | null>(null);

  // FA1 / FA2
  const [mostrarForm, setMostrarForm] = useState(false);
  const [turmaEdicao, setTurmaEdicao] = useState<Turma | null>(null);

  // FA3
  const [turmaInativar, setTurmaInativar] = useState<Turma | null>(null);
  const [inativando, setInativando] = useState(false);
  const [erroInativar, setErroInativar] = useState('');

  const totalPaginas = Math.max(1, Math.ceil(total / TAMANHO_PAGINA));

  async function carregar(filtrosBusca = filtrosAplicados, paginaBusca = pagina) {
    try {
      setCarregando(true);
      setErro('');
      const resposta = await turmasApi.listar(filtrosBusca, paginaBusca);
      setTurmas(resposta.results);
      setTotal(resposta.count);
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar as turmas.');
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    carregar();

    // Combos do formulário e dos filtros.
    turmasApi.cursos().then(setCursos).catch(() => setCursos([]));
    turmasApi.docentes().then(setDocentes).catch(() => setDocentes([]));
  }, []);

  function pesquisar(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFiltrosAplicados(filtros);
    setPagina(1);
    carregar(filtros, 1);
  }

  function limparFiltros() {
    setFiltros(FILTROS_VAZIOS);
    setFiltrosAplicados(FILTROS_VAZIOS);
    setPagina(1);
    carregar(FILTROS_VAZIOS, 1);
  }

  function irParaPagina(nova: number) {
    setPagina(nova);
    carregar(filtrosAplicados, nova);
  }

  // RNF03: botão "Copiar Código" com a Clipboard API.
  async function copiarCodigo(turma: Turma) {
    try {
      await navigator.clipboard.writeText(turma.cod_acesso_classroom);
      setCopiado(turma.id);
      setTimeout(() => setCopiado(null), 2000);
    } catch {
      setErro('Não foi possível copiar o código. Copie manualmente.');
    }
  }

  function abrirNova() {
    setTurmaEdicao(null);
    setMostrarForm(true);
  }

  function abrirEdicao(turma: Turma) {
    setTurmaEdicao(turma);
    setMostrarForm(true);
  }

  function aoSalvar(mensagem: string, turma: Turma) {
    setMostrarForm(false);
    // FA1 passo 6: M01 apresentando o código de acesso gerado.
    setSucesso(
      turmaEdicao
        ? mensagem
        : `${mensagem} Código de acesso: ${turma.cod_acesso_classroom}`,
    );
    carregar();
  }

  async function confirmarInativacao() {
    if (!turmaInativar) return;

    try {
      setInativando(true);
      setErroInativar('');
      const resposta = await turmasApi.inativar(turmaInativar.id);
      setTurmaInativar(null);
      setSucesso(resposta.mensagem || MSG.turma.M04);
      carregar();
    } catch (error: any) {
      // FE03: M07 (422).
      setErroInativar(error.response?.data?.detail || 'Não foi possível inativar a turma.');
    } finally {
      setInativando(false);
    }
  }

  return (
    <Container className="mt-4 mb-5">
      <div className="d-flex flex-wrap gap-2 justify-content-between align-items-center mb-4">
        <div>
          <h3>Gestão de Turmas</h3>
          <p className="text-muted mb-0">Turmas de TCC sob sua responsabilidade.</p>
        </div>

        <div className="d-flex gap-2">
          <Button variant="outline-secondary" onClick={() => navigate('/')}>
            Voltar
          </Button>
          <Button variant="success" onClick={abrirNova}>
            Nova Turma
          </Button>
        </div>
      </div>

      {erro && (
        <Alert variant="danger" dismissible onClose={() => setErro('')}>
          {erro}
        </Alert>
      )}

      {sucesso && (
        <Alert variant="success" dismissible onClose={() => setSucesso('')}>
          {sucesso}
        </Alert>
      )}

      <Card className="mb-3">
        <Card.Body>
          <Form onSubmit={pesquisar}>
            <Row className="g-2 align-items-end">
              <Col xs={6} md={2}>
                <Form.Label>Ano letivo</Form.Label>
                <Form.Control
                  inputMode="numeric"
                  maxLength={4}
                  placeholder="AAAA"
                  value={filtros.ano_letivo}
                  onChange={(e) =>
                    setFiltros({ ...filtros, ano_letivo: e.target.value.replace(/\D/g, '') })
                  }
                />
              </Col>
              <Col xs={6} md={2}>
                <Form.Label>Período</Form.Label>
                <Form.Select
                  value={filtros.periodo_letivo}
                  onChange={(e) => setFiltros({ ...filtros, periodo_letivo: e.target.value })}
                >
                  <option value="">Todos</option>
                  <option value="1">1º Semestre</option>
                  <option value="2">2º Semestre</option>
                </Form.Select>
              </Col>
              <Col xs={6} md={3}>
                <Form.Label>Curso</Form.Label>
                <Form.Select
                  value={filtros.id_curso}
                  onChange={(e) => setFiltros({ ...filtros, id_curso: e.target.value })}
                >
                  <option value="">Todos</option>
                  {cursos.map((curso) => (
                    <option key={curso.id} value={curso.id}>
                      {curso.sigla}
                    </option>
                  ))}
                </Form.Select>
              </Col>
              <Col xs={6} md={2}>
                <Form.Label>Nível</Form.Label>
                <Form.Select
                  value={filtros.ind_nivel_tcc}
                  onChange={(e) => setFiltros({ ...filtros, ind_nivel_tcc: e.target.value })}
                >
                  <option value="">Todos</option>
                  <option value="TCC1">TCC1</option>
                  <option value="TCC2">TCC2</option>
                </Form.Select>
              </Col>
              <Col md={3} className="d-flex gap-2">
                <Button type="submit" variant="primary" className="flex-fill">
                  Pesquisar
                </Button>
                <Button variant="outline-secondary" onClick={limparFiltros}>
                  Limpar
                </Button>
              </Col>
            </Row>
          </Form>
        </Card.Body>
      </Card>

      <Card>
        <Card.Body>
          {carregando ? (
            <div className="text-center my-4">
              <Spinner animation="border" />
              <p className="mt-2">Carregando turmas...</p>
            </div>
          ) : turmas.length === 0 ? (
            <Alert variant="info" className="mb-0">
              Nenhuma turma ativa encontrada.
            </Alert>
          ) : (
            <>
              <Table responsive hover className="mb-3 align-middle">
                <thead>
                  <tr>
                    <th>Turma</th>
                    <th>Ano/Período</th>
                    <th>Curso</th>
                    <th>Nível</th>
                    <th>Docente responsável</th>
                    <th>Matriculados</th>
                    <th>Código de acesso</th>
                    <th>Ações</th>
                  </tr>
                </thead>

                <tbody>
                  {turmas.map((turma) => (
                    <tr key={turma.id}>
                      <td>{turma.cod_turma}</td>
                      <td>
                        {turma.ano_letivo}/{turma.periodo_letivo}
                      </td>
                      <td>{turma.sigla_curso}</td>
                      <td>
                        <Badge bg="secondary">{turma.ind_nivel_tcc}</Badge>
                      </td>
                      <td>{turma.nome_docente_resp}</td>
                      <td>{turma.qtd_matriculados}</td>
                      <td className="text-nowrap">
                        <code className="me-2">{turma.cod_acesso_classroom}</code>
                        <Button
                          size="sm"
                          variant={copiado === turma.id ? 'success' : 'outline-secondary'}
                          onClick={() => copiarCodigo(turma)}
                        >
                          {copiado === turma.id ? 'Copiado!' : 'Copiar Código'}
                        </Button>
                      </td>
                      <td className="text-nowrap">
                        <Button
                          size="sm"
                          variant="primary"
                          className="me-1"
                          onClick={() => navigate(`/turmas/${turma.id}/alunos`)}
                        >
                          Alunos
                        </Button>
                        <Button
                          size="sm"
                          variant="outline-primary"
                          className="me-1"
                          onClick={() => navigate(`/turmas/${turma.id}/tccs`)}
                        >
                          Projetos
                        </Button>
                        <Button
                          size="sm"
                          variant="outline-primary"
                          className="me-1"
                          onClick={() => navigate(`/turmas/${turma.id}/assiduidade`)}
                        >
                          Assiduidade
                        </Button>
                        <Button
                          size="sm"
                          variant="outline-primary"
                          className="me-1"
                          onClick={() => abrirEdicao(turma)}
                        >
                          Editar
                        </Button>
                        <Button
                          size="sm"
                          variant="outline-danger"
                          onClick={() => {
                            setErroInativar('');
                            setTurmaInativar(turma);
                          }}
                        >
                          Inativar Turma
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>

              <div className="d-flex flex-wrap justify-content-between align-items-center">
                <small className="text-muted">
                  {total} turma(s) encontrada(s)
                </small>
                {totalPaginas > 1 && (
                  <Pagination className="mb-0">
                    <Pagination.Prev
                      disabled={pagina <= 1}
                      onClick={() => irParaPagina(pagina - 1)}
                    />
                    <Pagination.Item active>
                      {pagina} / {totalPaginas}
                    </Pagination.Item>
                    <Pagination.Next
                      disabled={pagina >= totalPaginas}
                      onClick={() => irParaPagina(pagina + 1)}
                    />
                  </Pagination>
                )}
              </div>
            </>
          )}
        </Card.Body>
      </Card>

      {usuario && (
        <TurmaFormModal
          show={mostrarForm}
          turma={turmaEdicao}
          cursos={cursos}
          docentes={docentes}
          idUsuario={usuario.id}
          onHide={() => setMostrarForm(false)}
          onSalvo={aoSalvar}
        />
      )}

      {/* FA3: modal bloqueante de confirmação (M03). */}
      <Modal
        show={turmaInativar !== null}
        onHide={() => !inativando && setTurmaInativar(null)}
        backdrop="static"
        centered
      >
        <Modal.Header closeButton={!inativando}>
          <Modal.Title>Inativar Turma</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {erroInativar && <Alert variant="danger">{erroInativar}</Alert>}
          <p className="mb-1">
            <strong>
              {turmaInativar?.cod_turma} ({turmaInativar?.ano_letivo}/
              {turmaInativar?.periodo_letivo})
            </strong>
          </p>
          <p className="mb-0">{MSG.turma.M03}</p>
        </Modal.Body>
        <Modal.Footer>
          <Button
            variant="secondary"
            onClick={() => setTurmaInativar(null)}
            disabled={inativando}
          >
            Cancelar
          </Button>
          <Button variant="danger" onClick={confirmarInativacao} disabled={inativando}>
            {inativando ? 'Inativando...' : 'Confirmar Inativação'}
          </Button>
        </Modal.Footer>
      </Modal>
    </Container>
  );
}
