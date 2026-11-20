import { useEffect, useMemo, useState } from 'react';
import { Alert, Badge, Button, Card, Container, Form, InputGroup, Spinner, Tab, Table, Tabs } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';

import { useAuth } from '../../auth/AuthContext';
import { matchApi } from '../../api/tccs';
import type { Compatibilidade, PainelMatch } from '../../types/tcc';
import PerfilAcademicoModal from './PerfilAcademicoModal';

// UC_005 FA01: "Match Aluno-Orientador". Só RECOMENDA: o vínculo é feito no
// cadastro do TCC (UC_004) pelo aluno, ou pelo Professor da Disciplina (FA02).
const COR: Record<Compatibilidade, { bg: string; texto: string; text?: 'dark' }> = {
  ALTA: { bg: 'success', texto: 'Alta' },
  MEDIA: { bg: 'primary', texto: 'Média' },
  BAIXA: { bg: 'info', texto: 'Baixa', text: 'dark' },
  NENHUMA: { bg: 'light', texto: 'Sem afinidade', text: 'dark' },
};

export default function MatchPage() {
  const navigate = useNavigate();
  const { temPerfil } = useAuth();
  const ehAluno = temPerfil('ALUNO');

  const [painel, setPainel] = useState<PainelMatch | null>(null);
  const [area, setArea] = useState('');
  const [tag, setTag] = useState('');
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const [perfilAberto, setPerfilAberto] = useState<number | null>(null);

  async function carregar(areaBusca?: string) {
    try {
      setCarregando(true);
      setErro('');
      const dados = await matchApi.painel(areaBusca);
      setPainel(dados);
      setArea(dados.area_utilizada);
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar o painel.');
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    carregar();
  }, []);

  // Aba "Diretório": filtro por tag de pesquisa.
  const recomendacoes = useMemo(() => {
    const termo = tag.trim().toLowerCase();
    const lista = painel?.recomendacoes ?? [];
    return termo ? lista.filter((d) => d.areas.some((a) => a.toLowerCase().includes(termo))) : lista;
  }, [painel, tag]);

  const podeIndicar = ehAluno && painel && !painel.tem_orientador;

  const tabelaRecomendacoes = (
    <>
      <Form
        className="mb-3"
        onSubmit={(e) => {
          e.preventDefault();
          carregar(area.trim());
        }}
      >
        <div className="d-flex flex-wrap gap-2">
          <InputGroup style={{ maxWidth: '36rem' }}>
            <InputGroup.Text>Área/tema</InputGroup.Text>
            <Form.Control
              placeholder="Ex.: Engenharia de Software, Inteligência Artificial"
              value={area}
              onChange={(e) => setArea(e.target.value)}
            />
            <Button type="submit">Buscar</Button>
          </InputGroup>
          <Form.Control
            style={{ maxWidth: '16rem' }}
            placeholder="Filtrar por tag de pesquisa"
            value={tag}
            onChange={(e) => setTag(e.target.value)}
          />
        </div>
        <Form.Text muted>
          Ordem: maior compatibilidade e, no empate, menor número de orientandos.
        </Form.Text>
      </Form>

      {!painel?.area_utilizada && (
        <Alert variant="info">Informe uma área/tema para calcular a compatibilidade.</Alert>
      )}

      <Table responsive hover className="align-middle mb-0">
        <thead>
          <tr>
            <th>Docente</th>
            <th>Compatibilidade</th>
            <th>Em comum</th>
            <th>Áreas de atuação</th>
            <th className="text-center">Orientandos</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {recomendacoes.map((d) => (
            <tr key={d.id}>
              <td>
                {d.titulacao && `${d.titulacao} `}{d.nome}
                {d.url_lattes && (
                  <div className="small"><a href={d.url_lattes} target="_blank" rel="noreferrer">Lattes</a></div>
                )}
              </td>
              <td>
                <Badge bg={COR[d.compatibilidade].bg} text={COR[d.compatibilidade].text} className="border">
                  {COR[d.compatibilidade].texto} · {d.pontuacao}
                </Badge>
              </td>
              <td className="small">{d.termos_em_comum.join(', ') || '—'}</td>
              <td className="small">{d.areas.join(', ') || '—'}</td>
              <td className="text-center">
                <Badge bg={d.acima_limite ? 'warning' : 'success'} text={d.acima_limite ? 'dark' : undefined}>
                  {d.qtd_orientandos}/{d.limite}
                </Badge>
              </td>
              <td className="text-nowrap">
                <Button size="sm" variant="outline-secondary" className="me-1" onClick={() => setPerfilAberto(d.id)}>
                  Ver perfil
                </Button>
                {podeIndicar && !painel?.tem_tcc && (
                  <Button size="sm" onClick={() => navigate(`/meu-tcc?orientador=${d.id}`)}>
                    Indicar / Direcionar Orientador
                  </Button>
                )}
              </td>
            </tr>
          ))}
          {recomendacoes.length === 0 && (
            <tr><td colSpan={6} className="text-muted">Nenhum docente encontrado.</td></tr>
          )}
        </tbody>
      </Table>
    </>
  );

  return (
    <Container className="mt-4 mb-5">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h3>Match Aluno-Orientador</h3>
          <p className="text-muted mb-0">Recomendações por afinidade temática. Nenhum vínculo é feito automaticamente.</p>
        </div>
        <Button variant="outline-secondary" onClick={() => navigate('/')}>Voltar</Button>
      </div>

      {erro && <Alert variant="danger">{erro}</Alert>}
      {ehAluno && painel?.tem_orientador && (
        <Alert variant="info">Você já tem orientador. A troca é feita pelo Professor da Disciplina.</Alert>
      )}
      {ehAluno && painel?.tem_tcc && !painel.tem_orientador && (
        <Alert variant="info">Seu TCC está sem orientador. Abra "Meu TCC" para indicar um.</Alert>
      )}

      {carregando && !painel ? (
        <div className="text-center my-5"><Spinner animation="border" /></div>
      ) : painel && (
        <Card>
          <Card.Body>
            {painel.alunos_sem_orientador === null ? (
              tabelaRecomendacoes
            ) : (
              <Tabs defaultActiveKey="alunos" className="mb-3">
                <Tab eventKey="alunos" title={`Alunos sem orientador (${painel.alunos_sem_orientador.length})`}>
                  <Table responsive hover className="align-middle mb-0">
                    <thead>
                      <tr>
                        <th>Aluno</th>
                        <th>Curso</th>
                        <th>Turma</th>
                        <th>Área/tema</th>
                        <th>Sugestões (top 3)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {painel.alunos_sem_orientador.map((a) => (
                        <tr key={a.id_aluno}>
                          <td>{a.nome_aluno}</td>
                          <td>{a.curso_origem}</td>
                          <td>{a.cod_turma} <Badge bg="secondary">{a.nivel_tcc}</Badge></td>
                          <td className="small">{a.area_interesse || <span className="text-muted">Não informada</span>}</td>
                          <td className="small">
                            {a.sugestoes.length === 0 ? '—' : a.sugestoes.map((s) => (
                              <div key={s.id}>
                                <Button variant="link" size="sm" className="p-0" onClick={() => setPerfilAberto(s.id)}>{s.nome}</Button>{' '}
                                <Badge bg={COR[s.compatibilidade].bg} text={COR[s.compatibilidade].text}>{s.pontuacao}</Badge>{' '}
                                <Badge bg={s.acima_limite ? 'warning' : 'success'} text={s.acima_limite ? 'dark' : undefined}>
                                  {s.qtd_orientandos}/{s.limite}
                                </Badge>
                              </div>
                            ))}
                          </td>
                        </tr>
                      ))}
                      {painel.alunos_sem_orientador.length === 0 && (
                        <tr><td colSpan={5} className="text-muted">Todos os alunos têm orientador.</td></tr>
                      )}
                    </tbody>
                  </Table>
                </Tab>
                <Tab eventKey="diretorio" title="Diretório de orientadores por área">
                  {tabelaRecomendacoes}
                </Tab>
              </Tabs>
            )}
          </Card.Body>
        </Card>
      )}

      <PerfilAcademicoModal idDocente={perfilAberto} onHide={() => setPerfilAberto(null)} />
    </Container>
  );
}
