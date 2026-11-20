import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Form, Modal, Table } from 'react-bootstrap';

import { bancasApi } from '../../api/bancas';
import type { Banca } from '../../types/banca';

// UC_009 P5-P8: painel de fechamento do Presidente (orientador).
interface Props {
  banca: Banca | null;
  onHide: () => void;
  onConsolidada: (mensagem: string) => void;
}

export default function FechamentoBancaModal({ banca, onHide, onConsolidada }: Props) {
  const [ressalvas, setRessalvas] = useState('');
  const [erro, setErro] = useState('');
  const [processando, setProcessando] = useState(false);

  useEffect(() => {
    setRessalvas('');
    setErro('');
  }, [banca]);

  if (!banca) return null;

  const notas = banca.membros.map((m) => Number(m.vl_nota_individual));
  const todos = banca.membros.every((m) => m.ind_submetido);
  const previa = todos ? (Math.round((notas.reduce((a, b) => a + b, 0) / notas.length) * 100) / 100).toFixed(2) : null;

  async function consolidar() {
    if (!banca) return;
    try {
      setProcessando(true);
      setErro('');
      const resposta = await bancasApi.consolidar(banca.id, ressalvas.trim());
      onConsolidada(resposta.mensagem);
    } catch (e: any) {
      setErro(e.response?.data?.detail || 'Não foi possível consolidar a banca.'); // FE01 / MSG03
    } finally {
      setProcessando(false);
    }
  }

  return (
    <Modal show onHide={() => !processando && onHide()} centered size="lg" backdrop="static">
      <Modal.Header closeButton={!processando}>
        <Modal.Title>Fechamento da banca</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        {erro && <Alert variant="warning">{erro}</Alert>}
        <p className="mb-2"><strong>{banca.nome_aluno}</strong> — {banca.titulo_tcc}</p>

        <Table size="sm" responsive>
          <thead>
            <tr><th>Examinador</th><th>Papel</th><th>Situação</th><th className="text-end">Nota</th></tr>
          </thead>
          <tbody>
            {banca.membros.map((m) => (
              <tr key={m.id}>
                <td>{m.nome}</td>
                <td>{m.papel}</td>
                <td>
                  <Badge bg={m.ind_submetido ? 'success' : 'secondary'}>{m.ind_submetido ? 'Submetida' : 'Pendente'}</Badge>
                </td>
                <td className="text-end">{m.vl_nota_individual ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </Table>

        {previa && (
          <p>
            Média prevista: <strong className="fs-5">{previa.replace('.', ',')}</strong>{' '}
            ({Number(previa) >= 7 ? (ressalvas.trim() ? 'Aprovado com ressalvas' : 'Aprovado') : 'Reprovado'})
          </p>
        )}

        <Form.Group controlId="ressalvas">
          <Form.Label>Ressalvas / correções recomendadas (opcional)</Form.Label>
          <Form.Control as="textarea" rows={3} maxLength={1000} value={ressalvas} onChange={(e) => setRessalvas(e.target.value)} />
          <Form.Text muted>Com ressalvas e média ≥ 7,00, o resultado é "Aprovado com ressalvas".</Form.Text>
        </Form.Group>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={onHide} disabled={processando}>Fechar</Button>
        <Button onClick={consolidar} disabled={processando}>
          {processando ? 'Gerando Ata...' : 'Consolidar Banca e Gerar Ata'}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}
