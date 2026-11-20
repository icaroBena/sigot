import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Container, Pagination, Spinner, Table } from 'react-bootstrap';
import { useNavigate, useParams } from 'react-router-dom';

import { tccsApi } from '../../api/tccs';
import type { Tcc } from '../../types/tcc';

const TAMANHO_PAGINA = 20;

// UC_003 Fluxo Principal: "Projetos da Turma" (professor) ou "Meus orientandos" (docente).
export default function TccsListaPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const idTurma = id ? Number(id) : undefined;

  const [tccs, setTccs] = useState<Tcc[]>([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');

  async function carregar(paginaBusca: number) {
    try {
      setCarregando(true);
      setErro('');
      const resposta = await tccsApi.listar(
        idTurma ? { id_turma: idTurma, page: paginaBusca } : { papel: 'orientando', page: paginaBusca },
      );
      setTccs(resposta.results);
      setTotal(resposta.count);
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar os trabalhos.');
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    setPagina(1);
    carregar(1);
  }, [id]);

  const totalPaginas = Math.max(1, Math.ceil(total / TAMANHO_PAGINA));

  return (
    <Container className="mt-4 mb-5">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h3>{idTurma ? 'Projetos da Turma' : 'Meus Orientandos'}</h3>
          <p className="text-muted mb-0">
            {idTurma
              ? 'Propostas de TCC cadastradas pelos alunos desta turma.'
              : 'Trabalhos em que você é orientador ou coorientador.'}
          </p>
        </div>
        <Button variant="outline-secondary" onClick={() => navigate(-1)}>
          Voltar
        </Button>
      </div>

      {erro && <Alert variant="danger">{erro}</Alert>}

      <Card>
        <Card.Body>
          {carregando ? (
            <div className="text-center my-4"><Spinner animation="border" /></div>
          ) : tccs.length === 0 ? (
            <Alert variant="info" className="mb-0">Nenhum trabalho encontrado.</Alert>
          ) : (
            <>
              <Table responsive hover className="align-middle">
                <thead>
                  <tr>
                    <th>Aluno</th>
                    <th>Curso</th>
                    <th>Nível</th>
                    <th>Título</th>
                    <th>Modalidade</th>
                    <th>Orientador</th>
                    <th>Coorientador</th>
                    <th>Atas pendentes</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {tccs.map((tcc) => (
                    <tr key={tcc.id}>
                      <td>{tcc.nome_aluno}</td>
                      <td>{tcc.curso_origem}</td>
                      <td><Badge bg="secondary">{tcc.nivel_tcc}</Badge></td>
                      <td>{tcc.txt_titulo}</td>
                      <td>{tcc.tp_modalidade === 'MONOGRAFIA' ? 'Monografia' : 'Artigo'}</td>
                      <td>
                        {tcc.orientador?.nome ?? '—'}
                        {tcc.orientador?.ind_alerta_sobrecarga && (
                          <Badge bg="warning" text="dark" className="ms-1" title="Acima do limite ideal">
                            !
                          </Badge>
                        )}
                      </td>
                      <td>{tcc.coorientador?.nome ?? '—'}</td>
                      <td>
                        {tcc.qtd_atas_pendentes > 0 ? (
                          <Badge bg="info">{tcc.qtd_atas_pendentes}</Badge>
                        ) : (
                          '—'
                        )}
                      </td>
                      <td>
                        <Button size="sm" variant="outline-primary" onClick={() => navigate(`/tccs/${tcc.id}`)}>
                          Ver
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>

              {totalPaginas > 1 && (
                <Pagination className="mb-0 justify-content-end">
                  <Pagination.Prev
                    disabled={pagina <= 1}
                    onClick={() => { setPagina(pagina - 1); carregar(pagina - 1); }}
                  />
                  <Pagination.Item active>{pagina} / {totalPaginas}</Pagination.Item>
                  <Pagination.Next
                    disabled={pagina >= totalPaginas}
                    onClick={() => { setPagina(pagina + 1); carregar(pagina + 1); }}
                  />
                </Pagination>
              )}
            </>
          )}
        </Card.Body>
      </Card>
    </Container>
  );
}
