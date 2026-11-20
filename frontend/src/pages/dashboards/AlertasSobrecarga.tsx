import { useCallback, useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Table } from 'react-bootstrap';

import { dashboardsApi, type PainelSobrecarga } from '../../api/dashboards';

// UC_004 A1.4 / UC_010: avisos amarelos de sobrecarga docente.
// O backend recalcula a situação a cada consulta; o botão "Atualizar"
// e a volta à página mostram sempre o estado atual.
export default function AlertasSobrecarga() {
  const [painel, setPainel] = useState<PainelSobrecarga | null>(null);
  const [carregando, setCarregando] = useState(false);

  const carregar = useCallback(async () => {
    try {
      setCarregando(true);
      setPainel(await dashboardsApi.alertasSobrecarga());
    } catch {
      setPainel(null); // alerta é informativo: falha não atrapalha a página
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    carregar();
  }, [carregar]);

  if (!painel) return null;

  const docentes = painel.docentes_em_sobrecarga;

  return (
    <>
      {painel.meus_alertas.map((alerta) => (
        <Alert key={`${alerta.ano_letivo}-${alerta.periodo_letivo}`} variant="warning" className="mb-3">
          <Alert.Heading as="h6" className="mb-1">Carga de orientação acima do limite ideal</Alert.Heading>
          {alerta.mensagem}
        </Alert>
      ))}

      {docentes !== null && docentes.length > 0 && (
        <Card border="warning" className="mb-4">
          <Card.Header className="bg-warning-subtle d-flex justify-content-between align-items-center">
            <strong>Docentes acima do limite ideal de orientandos</strong>
            <Button size="sm" variant="outline-dark" onClick={carregar} disabled={carregando}>
              {carregando ? 'Atualizando...' : 'Atualizar'}
            </Button>
          </Card.Header>
          <Card.Body className="p-0">
            <Table responsive className="mb-0 align-middle">
              <thead>
                <tr>
                  <th>Docente</th>
                  <th>Período</th>
                  <th className="text-center">Orientandos</th>
                </tr>
              </thead>
              <tbody>
                {docentes.map((d) => (
                  <tr key={`${d.id_docente}-${d.ano_letivo}-${d.periodo_letivo}`}>
                    <td>
                      {d.nome_docente}
                      <div className="small text-muted">{d.email_docente}</div>
                    </td>
                    <td>{d.ano_letivo}/{d.periodo_letivo}</td>
                    <td className="text-center">
                      <Badge bg="warning" text="dark">{d.qtd_orientandos}/{d.limite}</Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </Card.Body>
          <Card.Footer className="small text-muted">
            Aviso informativo: os vínculos foram permitidos (UC_004, RN01).
          </Card.Footer>
        </Card>
      )}
    </>
  );
}
