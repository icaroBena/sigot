import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Container, Spinner, Table } from 'react-bootstrap';
import { useNavigate, useParams } from 'react-router-dom';

import { atasApi } from '../../api/atas';
import type { Assiduidade, FaixaAssiduidade } from '../../types/ata';

// UC_006 FA02: "Monitor de Assiduidade da Turma" com semáforo (RN03).
const COR: Record<FaixaAssiduidade, { bg: string; text?: 'dark' }> = {
  REGULAR: { bg: 'success' },
  ATENCAO: { bg: 'warning', text: 'dark' },
  CRITICO: { bg: 'danger' },
};

function formatarData(iso: string | null) {
  if (!iso) return '—';
  const [ano, mes, dia] = iso.split('-');
  return `${dia}/${mes}/${ano}`;
}

export default function AssiduidadePage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [dados, setDados] = useState<Assiduidade | null>(null);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');

  useEffect(() => {
    atasApi
      .assiduidade(Number(id))
      .then(setDados)
      .catch((error) =>
        setErro(error.response?.data?.detail || 'Não foi possível carregar o monitor de assiduidade.'),
      )
      .finally(() => setCarregando(false));
  }, [id]);

  const contagem = (faixa: FaixaAssiduidade) =>
    dados?.alunos.filter((a) => a.faixa === faixa).length ?? 0;

  return (
    <Container className="mt-4 mb-5">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h3>Monitor de Assiduidade</h3>
          {dados && (
            <p className="text-muted mb-0">
              Turma {dados.turma.cod_turma} · {dados.turma.ano_letivo}/{dados.turma.periodo_letivo} ·{' '}
              {dados.turma.ind_nivel_tcc}
            </p>
          )}
        </div>
        <Button variant="outline-secondary" onClick={() => navigate(-1)}>
          Voltar
        </Button>
      </div>

      {erro && <Alert variant="danger">{erro}</Alert>}

      {carregando ? (
        <div className="text-center my-5"><Spinner animation="border" /></div>
      ) : dados && (
        <>
          <div className="d-flex flex-wrap gap-2 mb-3">
            <Badge bg="success" className="fs-6 fw-normal">Regular (até 15 dias): {contagem('REGULAR')}</Badge>
            <Badge bg="warning" text="dark" className="fs-6 fw-normal">Atenção (16 a 30 dias): {contagem('ATENCAO')}</Badge>
            <Badge bg="danger" className="fs-6 fw-normal">Risco crítico (+30 dias ou sem atas): {contagem('CRITICO')}</Badge>
          </div>

          <Card>
            <Card.Body>
              {dados.alunos.length === 0 ? (
                <Alert variant="info" className="mb-0">Nenhum aluno matriculado.</Alert>
              ) : (
                <Table responsive hover className="align-middle mb-0">
                  <thead>
                    <tr>
                      <th>Aluno</th>
                      <th>Orientador</th>
                      <th className="text-center">Atas</th>
                      <th className="text-center">Validadas</th>
                      <th>Última reunião</th>
                      <th className="text-center">Dias sem orientação</th>
                      <th>Situação</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    {dados.alunos.map((a) => (
                      <tr key={a.id_aluno}>
                        <td>
                          {a.nome_aluno}
                          <div className="small text-muted">{a.titulo_tcc ?? 'Sem proposta de TCC'}</div>
                        </td>
                        <td>{a.nome_orientador ?? '—'}</td>
                        <td className="text-center">{a.total_atas}</td>
                        <td className="text-center">{a.atas_validadas}</td>
                        <td>{formatarData(a.ultima_reuniao)}</td>
                        <td className="text-center">{a.dias_sem_reuniao ?? '—'}</td>
                        <td>
                          <Badge bg={COR[a.faixa].bg} text={COR[a.faixa].text}>
                            {a.rotulo_faixa}
                          </Badge>
                        </td>
                        <td>
                          {a.id_tcc && (
                            <Button size="sm" variant="outline-primary" onClick={() => navigate(`/tccs/${a.id_tcc}`)}>
                              Ver TCC
                            </Button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </Table>
              )}
            </Card.Body>
          </Card>
        </>
      )}
    </Container>
  );
}
