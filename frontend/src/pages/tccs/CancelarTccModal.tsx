import { useState } from 'react';
import { Alert, Button, Modal } from 'react-bootstrap';

import { tccsApi } from '../../api/tccs';
import { MSG } from '../../messages';
import type { Tcc } from '../../types/tcc';

// UC_003, FA3: modal de confirmação com M03.
interface Props {
  tcc: Tcc | null;
  onHide: () => void;
  onCancelado: (mensagem: string) => void;
}

export default function CancelarTccModal({ tcc, onHide, onCancelado }: Props) {
  const [cancelando, setCancelando] = useState(false);
  const [erro, setErro] = useState('');

  async function confirmar() {
    if (!tcc) return;
    try {
      setCancelando(true);
      setErro('');
      const resposta = await tccsApi.cancelar(tcc.id);
      onCancelado(resposta.mensagem || MSG.tcc.M04);
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'Não foi possível cancelar a proposta.');
    } finally {
      setCancelando(false);
    }
  }

  return (
    <Modal
      show={tcc !== null}
      onHide={() => !cancelando && onHide()}
      onExited={() => setErro('')}
      backdrop="static"
      centered
    >
      <Modal.Header closeButton={!cancelando}>
        <Modal.Title>Cancelar Registro de Proposta</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        {erro && <Alert variant="danger">{erro}</Alert>}
        <p className="mb-1"><strong>{tcc?.txt_titulo}</strong></p>
        <p className="mb-0">{MSG.tcc.M03}</p>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={onHide} disabled={cancelando}>
          Voltar
        </Button>
        <Button variant="danger" onClick={confirmar} disabled={cancelando}>
          {cancelando ? 'Cancelando...' : 'Confirmar cancelamento'}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}
