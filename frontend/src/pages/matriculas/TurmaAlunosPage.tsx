
import { useEffect, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Col,
  Container,
  Form,
  ListGroup,
  Modal,
  Row,
  Spinner,
  Table,
} from 'react-bootstrap';
import { useParams, useNavigate } from 'react-router-dom';

import { matriculasApi } from '../../api/matriculas';
import type { AlunoBusca, Matricula } from '../../types/matricula';
import { MSG } from '../../messages';

export default function TurmaAlunosPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const idTurma = Number(id);

  const [matriculas, setMatriculas] = useState<Matricula[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');

  const [busca, setBusca] = useState('');
  const [alunosEncontrados, setAlunosEncontrados] = useState<AlunoBusca[]>([]);
  const [buscandoAlunos, setBuscandoAlunos] = useState(false);
  const [alunoSelecionado, setAlunoSelecionado] = useState<number | null>(null);
  const [incluindo, setIncluindo] = useState(false);

  const [mostrarRemocao, setMostrarRemocao] = useState(false);
  const [alunoRemocao, setAlunoRemocao] = useState<Matricula | null>(null);
  const [justificativa, setJustificativa] = useState('');
  const [removendo, setRemovendo] = useState(false);

  async function carregarMatriculas() {
    try {
      setErro('');
      const resposta = await matriculasApi.listarDaTurma(idTurma);
      setMatriculas(resposta);
    } catch (error: any) {
      setErro(
        error.response?.data?.detail ||
        'Não foi possível carregar os alunos da turma.',
      );
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    if (!id || !Number.isInteger(idTurma) || idTurma <= 0) {
      setErro('Identificador da turma inválido.');
      setCarregando(false);
      return;
    }

    carregarMatriculas();
  }, [id]);

  async function pesquisarAlunos() {
    if (!busca.trim()) {
      setAlunosEncontrados([]);
      return;
    }

    try {
      setBuscandoAlunos(true);
      setErro('');

      const resposta = await matriculasApi.buscarAlunos(busca.trim());
      setAlunosEncontrados(resposta.results);
    } catch (error: any) {
      setErro(
        error.response?.data?.detail ||
        'Não foi possível pesquisar os alunos.',
      );
    } finally {
      setBuscandoAlunos(false);
    }
  }

  async function incluirAluno() {
    if (!alunoSelecionado) {
      setErro('Selecione um aluno para incluir.');
      return;
    }

    try {
      setIncluindo(true);
      setErro('');

      await matriculasApi.incluir(idTurma, alunoSelecionado);

      setBusca('');
      setAlunosEncontrados([]);
      setAlunoSelecionado(null);

      await carregarMatriculas();
    } catch (error: any) {
      setErro(
        error.response?.data?.detail ||
        error.response?.data?.mensagem ||
        'Não foi possível incluir o aluno.',
      );
    } finally {
      setIncluindo(false);
    }
  }

  function abrirRemocao(matricula: Matricula) {
    setAlunoRemocao(matricula);
    setJustificativa('');
    setErro('');
    setMostrarRemocao(true);
  }

  async function confirmarRemocao() {
    if (!alunoRemocao) return;

    if (justificativa.trim().length < 10) {
      setErro(MSG.matricula.justificativaObrigatoria);
      return;
    }

    try {
      setRemovendo(true);
      setErro('');

      await matriculasApi.remover(
        idTurma,
        alunoRemocao.id_aluno,
        justificativa.trim(),
      );

      setMostrarRemocao(false);
      setAlunoRemocao(null);
      setJustificativa('');

      await carregarMatriculas();
    } catch (error: any) {
      setErro(
        error.response?.data?.detail ||
        error.response?.data?.mensagem ||
        'Não foi possível remover o aluno.',
      );
    } finally {
      setRemovendo(false);
    }
  }

  return (
    <Container className="mt-4">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h3>Alunos da turma</h3>
          <p className="text-muted mb-0">
            Gerencie as matrículas dos alunos.
          </p>
        </div>

        <Button variant="outline-secondary" onClick={() => navigate(-1)}>
          Voltar
        </Button>
      </div>

      {erro && (
        <Alert variant="danger" dismissible onClose={() => setErro('')}>
          {erro}
        </Alert>
      )}

      <Card className="mb-4">
        <Card.Body>
          <Card.Title>Incluir aluno</Card.Title>

          <Form
            onSubmit={(event) => {
              event.preventDefault();
              pesquisarAlunos();
            }}
          >
            <Row className="align-items-end">
              <Col md={8}>
                <Form.Group>
                  <Form.Label>Nome, e-mail ou matrícula</Form.Label>
                  <Form.Control
                    value={busca}
                    onChange={(event) => {
                      setBusca(event.target.value);
                      setAlunoSelecionado(null);
                    }}
                    placeholder={MSG.matricula.buscaAluno}
                  />
                </Form.Group>
              </Col>

              <Col md={4} className="mt-3 mt-md-0">
                <Button
                  type="submit"
                  variant="outline-primary"
                  disabled={buscandoAlunos || !busca.trim()}
                  className="w-100"
                >
                  {buscandoAlunos ? 'Pesquisando...' : 'Pesquisar alunos'}
                </Button>
              </Col>
            </Row>
          </Form>

          {buscandoAlunos && (
            <div className="text-center mt-3">
              <Spinner animation="border" size="sm" />
            </div>
          )}

          {alunosEncontrados.length > 0 && (
            <ListGroup className="mt-3">
              {alunosEncontrados.map((aluno) => (
                <ListGroup.Item
                  key={aluno.id}
                  action
                  active={alunoSelecionado === aluno.id}
                  onClick={() => setAlunoSelecionado(aluno.id)}
                >
                  <strong>{aluno.nome}</strong>
                  <br />
                  <small>
                    {aluno.email} — Matrícula: {aluno.matricula}
                  </small>
                </ListGroup.Item>
              ))}
            </ListGroup>
          )}

          {!buscandoAlunos && busca.trim() && alunosEncontrados.length === 0 && (
            <Alert variant="info" className="mt-3 mb-0">
              {MSG.matricula.nenhumAluno}
            </Alert>
          )}

          {alunoSelecionado !== null && (
            <div className="mt-3">
              <Button
                variant="success"
                onClick={incluirAluno}
                disabled={incluindo}
              >
                {incluindo ? 'Incluindo...' : 'Incluir aluno selecionado'}
              </Button>
            </div>
          )}
        </Card.Body>
      </Card>

      <Card>
        <Card.Body>
          <Card.Title>
            Alunos matriculados ({matriculas.length})
          </Card.Title>

          {carregando ? (
            <div className="text-center my-4">
              <Spinner animation="border" />
              <p className="mt-2">Carregando alunos...</p>
            </div>
          ) : matriculas.length === 0 ? (
            <Alert variant="info">
              Ainda não existem alunos matriculados nesta turma.
            </Alert>
          ) : (
            <Table responsive hover>
              <thead>
                <tr>
                  <th>Aluno</th>
                  <th>Matrícula</th>
                  <th>E-mail</th>
                  <th>Curso de origem</th>
                  <th>Ingresso</th>
                  <th>Ações</th>
                </tr>
              </thead>

              <tbody>
                {matriculas.map((matricula) => (
                  <tr key={matricula.id}>
                    <td>{matricula.nome_aluno}</td>
                    <td>{matricula.matricula_aluno}</td>
                    <td>{matricula.email_aluno}</td>
                    <td>
                      {matricula.sigla_curso_origem}
                      {matricula.curso_diferente && (
                        <span className="text-warning ms-1">
                          (curso diferente)
                        </span>
                      )}
                    </td>
                    <td>
                      {matricula.tp_ingresso === 'CODIGO_ACESSO'
                        ? 'Código de acesso'
                        : 'Inclusão direta'}
                    </td>
                    <td>
                      <Button
                        size="sm"
                        variant="outline-danger"
                        onClick={() => abrirRemocao(matricula)}
                      >
                        Remover
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Card.Body>
      </Card>

      <Modal
        show={mostrarRemocao}
        onHide={() => {
          if (!removendo) {
            setMostrarRemocao(false);
            setErro('');
          }
        }}
        centered
      >
        <Modal.Header closeButton={!removendo}>
          <Modal.Title>Remover aluno da turma</Modal.Title>
        </Modal.Header>

        <Modal.Body>
          <p>
            Você está removendo:{' '}
            <strong>{alunoRemocao?.nome_aluno}</strong>
          </p>

          <Form.Group>
            <Form.Label>Justificativa da remoção</Form.Label>
            <Form.Control
              as="textarea"
              rows={4}
              value={justificativa}
              onChange={(event) => setJustificativa(event.target.value)}
              placeholder="Informe o motivo da remoção (mínimo de 10 caracteres)."
              disabled={removendo}
              maxLength={300}
            />
            <Form.Text muted>
              {justificativa.trim().length}/300 caracteres
            </Form.Text>
          </Form.Group>
        </Modal.Body>

        <Modal.Footer>
          <Button
            variant="secondary"
            onClick={() => setMostrarRemocao(false)}
            disabled={removendo}
          >
            Cancelar
          </Button>

          <Button
            variant="danger"
            onClick={confirmarRemocao}
            disabled={removendo || justificativa.trim().length < 10}
          >
            {removendo ? 'Removendo...' : 'Confirmar remoção'}
          </Button>
        </Modal.Footer>
      </Modal>
    </Container>
  );
}
