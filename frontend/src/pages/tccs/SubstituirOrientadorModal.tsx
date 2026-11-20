import { useEffect, useState } from 'react';
import { Alert, Button, Form, Modal } from 'react-bootstrap';

import { docentesApi, tccsApi } from '../../api/tccs';
import type { OrientadorAtivo, RespostaVinculo, Tcc } from '../../types/tcc';
import OrientadorSelect from './OrientadorSelect';

// UC_004, FA02: "Substituir Orientador" pelo Professor da Disciplina.
interface Props {
  tcc: Tcc | null;
  onHide: () => void;
  onSubstituido: (resposta: RespostaVinculo) => void;
}

export default function SubstituirOrientadorModal({ tcc, onHide, onSubstituido }: Props) {
  const [orientadores, setOrientadores] = useState<OrientadorAtivo[]>([]);
  const [idDocente, setIdDocente] = useState('');
  const [motivo, setMotivo] = useState('');
  const [erros, setErros] = useState<{ id_docente?: string; txt_motivo_troca?: string }>({});
  const [erro, setErro] = useState('');
  const [salvando, setSalvando] = useState(false);

  useEffect(() => {
    if (!tcc) return;
    setIdDocente('');
    setMotivo('');
    setErros({});
    setErro('');
    docentesApi
      .orientadoresAtivos({ area: tcc.txt_area_interesse, id_turma: tcc.id_turma })
      .then(setOrientadores)
      .catch(() => setErro('Não foi possível carregar a lista de orientadores.'));
  }, [tcc]);

  async function confirmar() {
    if (!tcc) return;

    const locais: typeof erros = {};
    if (!idDocente) locais.id_docente = 'Selecione o novo orientador.';
    if (!motivo.trim()) locais.txt_motivo_troca = 'Informe a justificativa da troca de orientador.';
    if (Object.keys(locais).length) {
      setErros(locais);
      return;
    }

    try {
      setSalvando(true);
      setErro('');
      const resposta = await tccsApi.substituirOrientador(tcc.id, Number(idDocente), motivo.trim());
      onSubstituido(resposta);
    } catch (error: any) {
      const data = error.response?.data ?? {};
      if (data.campo) {
        setErros({ [data.campo]: data.detail });
      } else if (data.txt_motivo_troca) {
        setErros({ txt_motivo_troca: String(data.txt_motivo_troca[0]) });
      } else {
        setErro(data.detail || 'Não foi possível substituir o orientador.');
      }
    } finally {
      setSalvando(false);
    }
  }

  const excluir = [tcc?.orientador?.id, tcc?.coorientador?.id].filter(
    (id): id is number => typeof id === 'number',
  );

  return (
    <Modal show={tcc !== null} onHide={() => !salvando && onHide()} backdrop="static" centered size="lg">
      <Modal.Header closeButton={!salvando}>
        <Modal.Title>Substituir Orientador</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        {erro && <Alert variant="danger">{erro}</Alert>}

        <p className="mb-3">
          Orientador atual: <strong>{tcc?.orientador?.nome ?? 'nenhum'}</strong>
        </p>

        <OrientadorSelect
          id="novo-orientador"
          label="Novo orientador *"
          placeholder="Selecione o Professor Orientador"
          orientadores={orientadores}
          value={idDocente}
          onChange={(v) => {
            setIdDocente(v);
            setErros((e) => ({ ...e, id_docente: undefined }));
          }}
          excluirIds={excluir}
          mostrarAlerta
          mostrarAfinidade
          erro={erros.id_docente}
        />

        <Form.Group className="mt-3" controlId="motivo">
          <Form.Label>Justificativa da troca *</Form.Label>
          <Form.Control
            as="textarea" rows={3} maxLength={250}
            placeholder="Informe a justificativa da troca de orientador"
            value={motivo}
            onChange={(e) => {
              setMotivo(e.target.value);
              setErros((er) => ({ ...er, txt_motivo_troca: undefined }));
            }}
            isInvalid={!!erros.txt_motivo_troca}
          />
          <Form.Control.Feedback type="invalid">{erros.txt_motivo_troca}</Form.Control.Feedback>
          <Form.Text muted>{motivo.length}/250 caracteres</Form.Text>
        </Form.Group>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={onHide} disabled={salvando}>
          Cancelar
        </Button>
        <Button variant="primary" onClick={confirmar} disabled={salvando}>
          {salvando ? 'Substituindo...' : 'Confirmar substituição'}
        </Button>
      </Modal.Footer>
    </Modal>
  );
}
