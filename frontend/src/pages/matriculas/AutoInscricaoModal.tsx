
import { useState } from 'react';
import {
  Alert,
  Button,
  Form,
  Modal,
  Spinner,
} from 'react-bootstrap';

import { matriculasApi } from '../../api/matriculas';
import { MSG } from '../../messages';

interface AutoInscricaoModalProps {
  show: boolean;
  onHide: () => void;
  onSucesso: () => void;
}

export default function AutoInscricaoModal({
  show,
  onHide,
  onSucesso,
}: AutoInscricaoModalProps) {
  const [codigo, setCodigo] = useState('');
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [carregando, setCarregando] = useState(false);

  function fechar() {
    setCodigo('');
    setErro('');
    setSucesso('');
    onHide();
  }

  async function confirmarInscricao(
    event: React.FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    setErro('');
    setSucesso('');

    const codigoFormatado = codigo.trim().toUpperCase();

    if (!codigoFormatado) {
      setErro(MSG.matricula.codigoInvalido);
      return;
    }

    try {
      setCarregando(true);

      const resposta =
        await matriculasApi.autoInscrever(codigoFormatado);

      setSucesso(resposta.mensagem || MSG.matricula.inscricaoSucesso);
      setCodigo('');

      onSucesso();
    } catch (error: any) {
      const mensagem =
        error.response?.data?.detail ||
        error.response?.data?.mensagem ||
        error.response?.data?.non_field_errors?.[0] ||
        MSG.matricula.codigoInvalido;

      setErro(mensagem);
    } finally {
      setCarregando(false);
    }
  }

  return (
    <Modal show={show} onHide={fechar} centered>
      <Form onSubmit={confirmarInscricao}>
        <Modal.Header closeButton>
          <Modal.Title>Entrar em uma turma</Modal.Title>
        </Modal.Header>

        <Modal.Body>
          <p>
            Informe o código de acesso fornecido pelo professor
            para realizar sua inscrição.
          </p>

          {erro && (
            <Alert variant="danger">
              {erro}
            </Alert>
          )}

          {sucesso && (
            <Alert variant="success">
              {sucesso}
            </Alert>
          )}

          <Form.Group>
            <Form.Label>Código de acesso</Form.Label>

            <Form.Control
              type="text"
              placeholder="Ex.: ABCD-1234"
              value={codigo}
              onChange={(event) =>
                setCodigo(event.target.value.toUpperCase())
              }
              disabled={carregando}
              maxLength={9}
              required
            />

            <Form.Text muted>
              Digite o código disponibilizado pelo professor.
            </Form.Text>
          </Form.Group>
        </Modal.Body>

        <Modal.Footer>
          <Button
            variant="secondary"
            onClick={fechar}
            disabled={carregando}
          >
            Fechar
          </Button>

          <Button
            variant="primary"
            type="submit"
            disabled={carregando}
          >
            {carregando ? (
              <>
                <Spinner
                  size="sm"
                  animation="border"
                  className="me-2"
                />
                Inscrevendo...
              </>
            ) : (
              'Realizar inscrição'
            )}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
