import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Form, Modal, Spinner } from 'react-bootstrap';

import { atasApi } from '../../api/atas';
import type { Ata, StatusAta } from '../../types/ata';
import AtaFormModal from './AtaFormModal';

// UC_006: linha do tempo das atas de um TCC.
// - Aluno autor: registra e ajusta atas não validadas.
// - Orientador titular: "Validar Ata" ou "Devolver para Ajustes" (FA01).
interface Props {
  idTcc: number;
  podeRegistrar: boolean;
  ehOrientador: boolean;
  temOrientador: boolean;
  onAlterado?: () => void;
}

const STATUS: Record<StatusAta, { texto: string; cor: string }> = {
  PENDENTE_VALIDACAO: { texto: 'Pendente de validação', cor: 'secondary' },
  VALIDADA: { texto: 'Validada', cor: 'success' },
  DEVOLVIDA_AJUSTE: { texto: 'Devolvida para ajuste', cor: 'warning' },
};

function formatarData(iso: string) {
  const [ano, mes, dia] = iso.slice(0, 10).split('-');
  return `${dia}/${mes}/${ano}`;
}

export default function AtasTcc({ idTcc, podeRegistrar, ehOrientador, temOrientador, onAlterado }: Props) {
  const [atas, setAtas] = useState<Ata[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');

  const [mostrarForm, setMostrarForm] = useState(false);
  const [ataEdicao, setAtaEdicao] = useState<Ata | null>(null);

  const [ataDevolucao, setAtaDevolucao] = useState<Ata | null>(null);
  const [obs, setObs] = useState('');
  const [erroObs, setErroObs] = useState('');
  const [processando, setProcessando] = useState<number | null>(null);

  async function carregar() {
    try {
      setErro('');
      setAtas(await atasApi.listarDoTcc(idTcc));
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar as atas.');
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    carregar();
  }, [idTcc]);

  function concluir(mensagem: string) {
    setSucesso(mensagem);
    carregar();
    onAlterado?.();
  }

  async function validar(ata: Ata) {
    try {
      setProcessando(ata.id);
      setErro('');
      concluir((await atasApi.validar(ata.id)).mensagem);
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'Não foi possível validar a ata.');
    } finally {
      setProcessando(null);
    }
  }

  async function confirmarDevolucao() {
    if (!ataDevolucao) return;
    if (!obs.trim()) {
      setErroObs('Informe o que precisa ser ajustado na ata.');
      return;
    }
    try {
      setProcessando(ataDevolucao.id);
      const resposta = await atasApi.devolver(ataDevolucao.id, obs.trim());
      setAtaDevolucao(null);
      concluir(resposta.mensagem);
    } catch (error: any) {
      const data = error.response?.data ?? {};
      setErroObs(data.txt_obs_devolucao?.[0] || data.detail || 'Não foi possível devolver a ata.');
    } finally {
      setProcessando(null);
    }
  }

  return (
    <Card className="mt-4">
      <Card.Body>
        <div className="d-flex flex-wrap gap-2 justify-content-between align-items-center mb-3">
          <Card.Title className="mb-0">Atas de Reunião</Card.Title>
          {podeRegistrar && temOrientador && (
            <Button
              size="sm"
              onClick={() => {
                setAtaEdicao(null);
                setMostrarForm(true);
              }}
            >
              Registrar Nova Ata
            </Button>
          )}
        </div>

        {podeRegistrar && !temOrientador && (
          <Alert variant="info">É necessário ter um orientador vinculado para registrar atas.</Alert>
        )}
        {erro && <Alert variant="danger" dismissible onClose={() => setErro('')}>{erro}</Alert>}
        {sucesso && <Alert variant="success" dismissible onClose={() => setSucesso('')}>{sucesso}</Alert>}

        {carregando ? (
          <div className="text-center my-3"><Spinner animation="border" size="sm" /></div>
        ) : atas.length === 0 ? (
          <p className="text-muted mb-0">Nenhuma ata registrada.</p>
        ) : (
          atas.map((ata) => (
            <div key={ata.id} className="border rounded p-3 mb-2">
              <div className="d-flex flex-wrap gap-2 justify-content-between align-items-center">
                <strong>Encontro de {formatarData(ata.dt_reuniao)}</strong>
                <Badge bg={STATUS[ata.status_ata].cor} text={ata.status_ata === 'DEVOLVIDA_AJUSTE' ? 'dark' : undefined}>
                  {STATUS[ata.status_ata].texto}
                </Badge>
              </div>

              <div className="mt-2 small">
                <div className="fw-semibold">Pauta/Resumo</div>
                <div style={{ whiteSpace: 'pre-wrap' }}>{ata.txt_pauta_resumo}</div>
                <div className="fw-semibold mt-2">Próximos passos</div>
                <div style={{ whiteSpace: 'pre-wrap' }}>{ata.txt_proximos_passos}</div>
                {ata.status_ata === 'DEVOLVIDA_AJUSTE' && ata.txt_obs_devolucao && (
                  <div className="mt-2 text-warning-emphasis">
                    <strong>Ajuste solicitado:</strong> {ata.txt_obs_devolucao}
                  </div>
                )}
                {ata.dt_validacao_orientador && (
                  <div className="mt-2 text-muted">
                    Validada em {formatarData(ata.dt_validacao_orientador)}
                  </div>
                )}
              </div>

              <div className="d-flex flex-wrap gap-2 mt-2">
                {podeRegistrar && ata.status_ata !== 'VALIDADA' && (
                  <Button
                    size="sm"
                    variant="outline-primary"
                    onClick={() => {
                      setAtaEdicao(ata);
                      setMostrarForm(true);
                    }}
                  >
                    Ajustar ata
                  </Button>
                )}
                {ehOrientador && ata.status_ata === 'PENDENTE_VALIDACAO' && (
                  <>
                    <Button
                      size="sm"
                      variant="success"
                      disabled={processando === ata.id}
                      onClick={() => validar(ata)}
                    >
                      Validar Ata
                    </Button>
                    <Button
                      size="sm"
                      variant="outline-warning"
                      disabled={processando === ata.id}
                      onClick={() => {
                        setObs('');
                        setErroObs('');
                        setAtaDevolucao(ata);
                      }}
                    >
                      Devolver para Ajustes
                    </Button>
                  </>
                )}
              </div>
            </div>
          ))
        )}
      </Card.Body>

      <AtaFormModal
        show={mostrarForm}
        idTcc={idTcc}
        ata={ataEdicao}
        onHide={() => setMostrarForm(false)}
        onSalvo={(resposta) => {
          setMostrarForm(false);
          concluir(resposta.mensagem);
        }}
      />

      <Modal show={ataDevolucao !== null} onHide={() => !processando && setAtaDevolucao(null)} centered>
        <Modal.Header closeButton={!processando}>
          <Modal.Title>Devolver para Ajustes</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <Form.Group controlId="obs-devolucao">
            <Form.Label>O que precisa ser ajustado? *</Form.Label>
            <Form.Control
              as="textarea" rows={4} maxLength={500}
              value={obs}
              onChange={(e) => {
                setObs(e.target.value);
                setErroObs('');
              }}
              isInvalid={!!erroObs}
            />
            <Form.Control.Feedback type="invalid">{erroObs}</Form.Control.Feedback>
            <Form.Text muted>{obs.length}/500 caracteres</Form.Text>
          </Form.Group>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setAtaDevolucao(null)} disabled={!!processando}>
            Cancelar
          </Button>
          <Button variant="warning" onClick={confirmarDevolucao} disabled={!!processando}>
            Confirmar devolução
          </Button>
        </Modal.Footer>
      </Modal>
    </Card>
  );
}
