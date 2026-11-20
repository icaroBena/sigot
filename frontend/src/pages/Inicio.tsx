
import { useEffect, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Col,
  Container,
  Row,
  Spinner,
} from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';

import { useAuth } from '../auth/AuthContext';
import { matriculasApi } from '../api/matriculas';
import AutoInscricaoModal from './matriculas/AutoInscricaoModal';
import AlertasSobrecarga from './dashboards/AlertasSobrecarga';
import type { MinhaMatricula } from '../types/matricula';
import { MSG } from '../messages';

export default function Inicio() {
  const { usuario, logout, temPerfil } = useAuth();
  const navigate = useNavigate();

  const ehAluno = temPerfil('ALUNO');
  const ehProfessorDisciplina = temPerfil('PROFESSOR_DISCIPLINA');
  const ehDocente =
    ehProfessorDisciplina || temPerfil('ORIENTADOR') || temPerfil('COORDENADOR_CURSO');

  const [matriculas, setMatriculas] = useState<MinhaMatricula[]>([]);
  const [carregando, setCarregando] = useState(ehAluno);
  const [erro, setErro] = useState('');
  const [mostrarModal, setMostrarModal] = useState(false);

  function sair() {
    logout();
    navigate('/login');
  }

  async function carregarMatriculas() {
    try {
      setErro('');

      const resposta = await matriculasApi.minhas();

      setMatriculas(resposta.results);
    } catch {
      setErro('Não foi possível carregar suas turmas.');
    } finally {
      setCarregando(false);
    }
  }

  // /matriculas/minhas/ só existe para ALUNO; os outros perfis não chamam.
  useEffect(() => {
    if (ehAluno) carregarMatriculas();
  }, [ehAluno]);

  async function atualizarMatriculas() {
    await carregarMatriculas();
    setMostrarModal(false);
  }

  return (
    <Container className="mt-5">
      <Row className="align-items-center mb-4">
        <Col>
          <h3>Olá, {usuario?.first_name}!</h3>
          <p>
            Seus perfis: {usuario?.perfis.join(', ') || 'nenhum'}
          </p>
        </Col>

        <Col xs="auto">
          <Button variant="outline-secondary" onClick={sair}>
            Sair
          </Button>
        </Col>
      </Row>

      {ehDocente && <AlertasSobrecarga />}

      {(ehDocente || ehAluno) && (
        <Row className="mb-4 g-3">
          <Col md={6} lg={4}>
            <Card className="h-100">
              <Card.Body className="d-flex flex-column">
                <Card.Title>Mural Digital de TCC2</Card.Title>
                <Card.Text>
                  {ehAluno
                    ? 'Aprovado em TCC2? Publique seu trabalho na vitrine do campus.'
                    : 'Vitrine pública dos TCC2 aprovados (modo TV).'}
                </Card.Text>
                <div className="mt-auto d-flex flex-wrap gap-2">
                  <Button variant="outline-primary" href="/mural-tcc" target="_blank">Ver mural</Button>
                  {ehAluno && <Button onClick={() => navigate('/mural/publicar')}>Publicar</Button>}
                  {ehProfessorDisciplina && (
                    <Button variant="outline-secondary" onClick={() => navigate('/mural/moderacao')}>Moderar</Button>
                  )}
                </div>
              </Card.Body>
            </Card>
          </Col>

          {ehAluno && (
            <Col md={6} lg={4}>
              <Card className="h-100">
                <Card.Body className="d-flex flex-column">
                  <Card.Title>Meu TCC</Card.Title>
                  <Card.Text>
                    Cadastre e atualize os dados do seu trabalho e indique o orientador.
                  </Card.Text>
                  <Button className="mt-auto" onClick={() => navigate('/meu-tcc')}>
                    Abrir Meu TCC
                  </Button>
                </Card.Body>
              </Card>
            </Col>
          )}

          {ehProfessorDisciplina && (
            <Col md={6} lg={4}>
              <Card className="h-100">
                <Card.Body className="d-flex flex-column">
                  <Card.Title>Gestão de Turmas</Card.Title>
                  <Card.Text>
                    Veja suas turmas de TCC, copie o código de acesso e
                    gerencie os alunos e os projetos.
                  </Card.Text>
                  <Button className="mt-auto" onClick={() => navigate('/turmas')}>
                    Abrir Gestão de Turmas
                  </Button>
                </Card.Body>
              </Card>
            </Col>
          )}

          <Col md={6} lg={4}>
            <Card className="h-100">
              <Card.Body className="d-flex flex-column">
                <Card.Title>Google Agenda</Card.Title>
                <Card.Text>Receba as bancas direto na sua agenda Google (opcional).</Card.Text>
                <Button className="mt-auto" variant="outline-primary" onClick={() => navigate('/integracoes')}>
                  Configurar
                </Button>
              </Card.Body>
            </Card>
          </Col>

          <Col md={6} lg={4}>
            <Card className="h-100">
              <Card.Body className="d-flex flex-column">
                <Card.Title>Match Aluno-Orientador</Card.Title>
                <Card.Text>
                  {ehAluno
                    ? 'Veja os orientadores mais compatíveis com o seu tema.'
                    : 'Alunos sem orientador e recomendações por afinidade.'}
                </Card.Text>
                <Button className="mt-auto" variant="outline-primary" onClick={() => navigate('/match')}>
                  Abrir painel
                </Button>
              </Card.Body>
            </Card>
          </Col>

          <Col md={6} lg={4}>
            <Card className="h-100">
              <Card.Body className="d-flex flex-column">
                <Card.Title>{ehProfessorDisciplina ? 'Bancas Examinadoras' : 'Minhas Bancas'}</Card.Title>
                <Card.Text>
                  {ehProfessorDisciplina
                    ? 'Agende defesas, componha a banca e envie os convites.'
                    : 'Defesas de TCC em que você participa.'}
                </Card.Text>
                <Button className="mt-auto" variant="outline-primary" onClick={() => navigate('/bancas')}>
                  {ehProfessorDisciplina ? 'Gerenciar bancas' : 'Ver bancas'}
                </Button>
              </Card.Body>
            </Card>
          </Col>

          {ehProfessorDisciplina && (
            <Col md={6} lg={4}>
              <Card className="h-100">
                <Card.Body className="d-flex flex-column">
                  <Card.Title>Instrumentos de Avaliação</Card.Title>
                  <Card.Text>
                    Planilhas, critérios e pesos usados pelas bancas de defesa.
                  </Card.Text>
                  <Button className="mt-auto" variant="outline-primary" onClick={() => navigate('/instrumentos')}>
                    Configurar critérios
                  </Button>
                </Card.Body>
              </Card>
            </Col>
          )}

          {ehDocente && (
            <>
              <Col md={6} lg={4}>
                <Card className="h-100 border-primary">
                  <Card.Body className="d-flex flex-column">
                    <Card.Title>Painel de Indicadores</Card.Title>
                    <Card.Text>Dashboard do seu perfil e os 5 relatórios gerenciais (PDF/CSV).</Card.Text>
                    <Button className="mt-auto" onClick={() => navigate('/dashboard')}>
                      Abrir painel
                    </Button>
                  </Card.Body>
                </Card>
              </Col>
              <Col md={6} lg={4}>
                <Card className="h-100">
                  <Card.Body className="d-flex flex-column">
                    <Card.Title>Meus Orientandos</Card.Title>
                    <Card.Text>
                      Trabalhos em que você é orientador ou coorientador.
                    </Card.Text>
                    <Button className="mt-auto" variant="outline-primary" onClick={() => navigate('/orientandos')}>
                      Ver orientandos
                    </Button>
                  </Card.Body>
                </Card>
              </Col>
              <Col md={6} lg={4}>
                <Card className="h-100">
                  <Card.Body className="d-flex flex-column">
                    <Card.Title>Meu Perfil Acadêmico</Card.Title>
                    <Card.Text>
                      Lattes e áreas de interesse. Sem Lattes você não aparece como orientador.
                    </Card.Text>
                    <Button className="mt-auto" variant="outline-primary" onClick={() => navigate('/perfil-docente')}>
                      Editar perfil
                    </Button>
                  </Card.Body>
                </Card>
              </Col>
            </>
          )}
        </Row>
      )}

      {ehAluno && (
        <>
          <div className="d-flex justify-content-between align-items-center mb-3">
            <h4>Minhas turmas</h4>

            <Button
              variant="primary"
              onClick={() => setMostrarModal(true)}
            >
              Entrar em uma turma
            </Button>
          </div>

          {erro && (
            <Alert variant="danger">
              {erro}
            </Alert>
          )}

          {carregando ? (
            <div className="text-center my-4">
              <Spinner animation="border" />
              <p className="mt-2">Carregando suas turmas...</p>
            </div>
          ) : matriculas.length === 0 ? (
            <Alert variant="info">
              {MSG.matricula.nenhumaMatricula}
            </Alert>
          ) : (
            <Row>
              {matriculas.map((matricula) => (
                <Col md={6} lg={4} key={matricula.id} className="mb-3">
                  <Card>
                    <Card.Body>
                      <Card.Title>
                        Turma {matricula.cod_turma}
                      </Card.Title>

                      <Card.Text>
                        <strong>Ano:</strong> {matricula.ano_letivo}
                        <br />

                        <strong>Período:</strong>{' '}
                        {matricula.periodo_letivo}
                        <br />

                        <strong>Nível:</strong>{' '}
                        {matricula.ind_nivel_tcc}
                        <br />

                        <strong>Curso:</strong>{' '}
                        {matricula.sigla_curso_turma}
                      </Card.Text>
                    </Card.Body>
                  </Card>
                </Col>
              ))}
            </Row>
          )}

          <AutoInscricaoModal
            show={mostrarModal}
            onHide={() => setMostrarModal(false)}
            onSucesso={atualizarMatriculas}
          />
        </>
      )}

      {!ehAluno && !ehDocente && (
        <Alert variant="info">
          As funcionalidades do seu perfil ainda estão em desenvolvimento.
        </Alert>
      )}
    </Container>
  );
}
