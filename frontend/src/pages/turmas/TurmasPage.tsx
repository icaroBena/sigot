import { useEffect, useState } from 'react';
import {
  Alert,
  Badge,
  Button,
  Card,
  Container,
  Spinner,
  Table,
} from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';

import { turmasApi } from '../../api/turmas';
import type { Turma } from '../../types/turma';

export default function TurmasPage() {
  const navigate = useNavigate();

  const [turmas, setTurmas] = useState<Turma[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const [copiado, setCopiado] = useState<number | null>(null);

  useEffect(() => {
    async function carregar() {
      try {
        setErro('');
        setTurmas(await turmasApi.listar());
      } catch (error: any) {
        setErro(
          error.response?.data?.detail ||
          'Não foi possível carregar as turmas.',
        );
      } finally {
        setCarregando(false);
      }
    }

    carregar();
  }, []);

  async function copiarCodigo(turma: Turma) {
    try {
      await navigator.clipboard.writeText(turma.cod_acesso_classroom);
      setCopiado(turma.id);
      setTimeout(() => setCopiado(null), 2000);
    } catch {
      setErro('Não foi possível copiar o código. Copie manualmente.');
    }
  }

  return (
    <Container className="mt-4">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h3>Gestão de Turmas</h3>
          <p className="text-muted mb-0">
            Turmas de TCC sob sua responsabilidade.
          </p>
        </div>

        <Button variant="outline-secondary" onClick={() => navigate('/')}>
          Voltar
        </Button>
      </div>

      {erro && (
        <Alert variant="danger" dismissible onClose={() => setErro('')}>
          {erro}
        </Alert>
      )}

      <Card>
        <Card.Body>
          {carregando ? (
            <div className="text-center my-4">
              <Spinner animation="border" />
              <p className="mt-2">Carregando turmas...</p>
            </div>
          ) : turmas.length === 0 ? (
            <Alert variant="info" className="mb-0">
              Você ainda não é responsável por nenhuma turma ativa.
            </Alert>
          ) : (
            <Table responsive hover className="mb-0 align-middle">
              <thead>
                <tr>
                  <th>Turma</th>
                  <th>Período</th>
                  <th>Curso</th>
                  <th>Nível</th>
                  <th>Código de acesso</th>
                  <th>Alunos</th>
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
                    <td>
                      <code className="me-2">
                        {turma.cod_acesso_classroom}
                      </code>
                      <Button
                        size="sm"
                        variant={
                          copiado === turma.id
                            ? 'success'
                            : 'outline-secondary'
                        }
                        onClick={() => copiarCodigo(turma)}
                      >
                        {copiado === turma.id ? 'Copiado!' : 'Copiar'}
                      </Button>
                    </td>
                    <td>{turma.qtd_matriculados}</td>
                    <td>
                      <Button
                        size="sm"
                        variant="primary"
                        onClick={() =>
                          navigate(`/turmas/${turma.id}/alunos`)
                        }
                      >
                        Alunos
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Card.Body>
      </Card>
    </Container>
  );
}
