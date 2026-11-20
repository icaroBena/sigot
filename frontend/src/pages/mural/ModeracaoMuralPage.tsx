import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Container, Spinner, Table } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';

import { muralApi, type CardMural } from '../../api/mural';

// UC_011: moderação do mural pelo Professor da Disciplina (suas turmas).
export default function ModeracaoMuralPage() {
  const navigate = useNavigate();
  const [cards, setCards] = useState<CardMural[] | null>(null);
  const [erro, setErro] = useState('');

  useEffect(() => {
    muralApi.moderacao().then(setCards).catch(() => setErro('Não foi possível carregar as publicações.'));
  }, []);

  async function alternar(card: CardMural) {
    try {
      const { publicacao } = await muralApi.moderar(card.id, !card.ind_publicado);
      setCards((lista) => lista?.map((c) => (c.id === card.id ? publicacao : c)) ?? null);
    } catch {
      setErro('Não foi possível alterar a publicação.');
    }
  }

  return (
    <Container className="mt-4 mb-5">
      <div className="d-flex flex-wrap gap-2 justify-content-between align-items-center mb-3">
        <h3 className="mb-0">Mural Digital — Moderação</h3>
        <div className="d-flex gap-2">
          <Button variant="outline-primary" href="/mural-tcc" target="_blank">Abrir mural público</Button>
          <Button variant="outline-secondary" onClick={() => navigate('/')}>Voltar</Button>
        </div>
      </div>
      {erro && <Alert variant="danger">{erro}</Alert>}
      {!cards ? <Spinner animation="border" /> : (
        <Card>
          <Card.Body>
            {cards.length === 0 ? <Alert variant="info" className="mb-0">Nenhum aluno das suas turmas publicou ainda.</Alert> : (
              <Table responsive hover className="align-middle mb-0">
                <thead><tr><th>Aluno</th><th>Trabalho</th><th>Período</th><th>Situação</th><th></th></tr></thead>
                <tbody>
                  {cards.map((c) => (
                    <tr key={c.id}>
                      <td>{c.autor}</td>
                      <td className="small">{c.titulo}</td>
                      <td>{c.periodo}</td>
                      <td><Badge bg={c.ind_publicado ? 'success' : 'secondary'}>{c.ind_publicado ? 'Visível' : 'Oculto'}</Badge></td>
                      <td>
                        <Button size="sm" variant={c.ind_publicado ? 'outline-danger' : 'outline-success'} onClick={() => alternar(c)}>
                          {c.ind_publicado ? 'Ocultar' : 'Exibir'}
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            )}
          </Card.Body>
        </Card>
      )}
    </Container>
  );
}
