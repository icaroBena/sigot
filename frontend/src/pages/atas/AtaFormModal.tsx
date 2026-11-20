import { useEffect, useState } from 'react';
import { Alert, Button, Form, Modal } from 'react-bootstrap';

import { atasApi } from '../../api/atas';
import { MSG } from '../../messages';
import type { Ata, AtaPayload, RespostaAta } from '../../types/ata';

// UC_006 P2-P8: "Registrar Nova Ata" (ou ajustar ata devolvida/pendente).
interface Props {
  show: boolean;
  idTcc: number;
  ata: Ata | null; // null = nova ata
  onHide: () => void;
  onSalvo: (resposta: RespostaAta) => void;
}

type Erros = Partial<Record<keyof AtaPayload, string>>;

// Data de hoje no fuso local, no formato do <input type="date">.
export function hojeLocal() {
  const d = new Date();
  const mes = String(d.getMonth() + 1).padStart(2, '0');
  const dia = String(d.getDate()).padStart(2, '0');
  return `${d.getFullYear()}-${mes}-${dia}`;
}

export default function AtaFormModal({ show, idTcc, ata, onHide, onSalvo }: Props) {
  const [form, setForm] = useState<AtaPayload>({ dt_reuniao: '', txt_pauta_resumo: '', txt_proximos_passos: '' });
  const [erros, setErros] = useState<Erros>({});
  const [erro, setErro] = useState('');
  const [salvando, setSalvando] = useState(false);

  useEffect(() => {
    if (!show) return;
    setForm({
      dt_reuniao: ata?.dt_reuniao ?? hojeLocal(),
      txt_pauta_resumo: ata?.txt_pauta_resumo ?? '',
      txt_proximos_passos: ata?.txt_proximos_passos ?? '',
    });
    setErros({});
    setErro('');
  }, [show, ata]);

  function alterar(campo: keyof AtaPayload, valor: string) {
    setForm((f) => ({ ...f, [campo]: valor }));
    setErros((e) => ({ ...e, [campo]: undefined }));
  }

  async function salvar(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErro('');

    const locais: Erros = {};
    if (!form.dt_reuniao) locais.dt_reuniao = 'Informe a data do encontro.';
    else if (form.dt_reuniao > hojeLocal()) locais.dt_reuniao = MSG.ata.MSG04; // RN01
    if (form.txt_pauta_resumo.trim().length < 20) {
      locais.txt_pauta_resumo = 'Descreva os pontos tratados na reunião (mínimo de 20 caracteres).';
    }
    if (!form.txt_proximos_passos.trim()) locais.txt_proximos_passos = 'Informe os próximos passos acordados.';
    if (Object.keys(locais).length) {
      setErros(locais);
      return;
    }

    const dados: AtaPayload = {
      dt_reuniao: form.dt_reuniao,
      txt_pauta_resumo: form.txt_pauta_resumo.trim(),
      txt_proximos_passos: form.txt_proximos_passos.trim(),
    };

    try {
      setSalvando(true);
      const resposta = ata ? await atasApi.atualizar(ata.id, dados) : await atasApi.registrar(idTcc, dados);
      onSalvo(resposta);
    } catch (error: any) {
      const status = error.response?.status;
      const data = error.response?.data ?? {};

      if (data.campo) {
        setErros({ [data.campo]: data.detail } as Erros); // FE01: MSG04 no campo de data
      } else if (status === 400) {
        const api: Erros = {};
        for (const [campo, msgs] of Object.entries(data)) {
          api[campo as keyof AtaPayload] = Array.isArray(msgs) ? String(msgs[0]) : String(msgs);
        }
        setErros(api);
      } else {
        setErro(data.detail || 'Não foi possível salvar a ata.');
      }
    } finally {
      setSalvando(false);
    }
  }

  return (
    <Modal show={show} onHide={() => !salvando && onHide()} backdrop="static" centered size="lg">
      <Form noValidate onSubmit={salvar}>
        <Modal.Header closeButton={!salvando}>
          <Modal.Title>{ata ? 'Ajustar Ata de Reunião' : 'Registrar Nova Ata'}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {erro && <Alert variant="danger">{erro}</Alert>}
          {ata?.status_ata === 'DEVOLVIDA_AJUSTE' && ata.txt_obs_devolucao && (
            <Alert variant="warning">
              <strong>Ajuste solicitado pelo orientador:</strong> {ata.txt_obs_devolucao}
            </Alert>
          )}

          <Form.Group className="mb-3" controlId="dt_reuniao">
            <Form.Label>Data do encontro *</Form.Label>
            <Form.Control
              type="date"
              max={hojeLocal()}
              value={form.dt_reuniao}
              onChange={(e) => alterar('dt_reuniao', e.target.value)}
              isInvalid={!!erros.dt_reuniao}
              style={{ maxWidth: '14rem' }}
            />
            <Form.Control.Feedback type="invalid">{erros.dt_reuniao}</Form.Control.Feedback>
          </Form.Group>

          <Form.Group className="mb-3" controlId="pauta">
            <Form.Label>Pauta/Resumo das discussões *</Form.Label>
            <Form.Control
              as="textarea" rows={5} maxLength={2000}
              placeholder="Descreva os pontos tratados na reunião..."
              value={form.txt_pauta_resumo}
              onChange={(e) => alterar('txt_pauta_resumo', e.target.value)}
              isInvalid={!!erros.txt_pauta_resumo}
            />
            <Form.Control.Feedback type="invalid">{erros.txt_pauta_resumo}</Form.Control.Feedback>
            <Form.Text muted>{form.txt_pauta_resumo.length}/2000 caracteres</Form.Text>
          </Form.Group>

          <Form.Group controlId="passos">
            <Form.Label>Próximos passos acordados *</Form.Label>
            <Form.Control
              as="textarea" rows={3} maxLength={1000}
              placeholder="Liste as tarefas e metas para o próximo encontro..."
              value={form.txt_proximos_passos}
              onChange={(e) => alterar('txt_proximos_passos', e.target.value)}
              isInvalid={!!erros.txt_proximos_passos}
            />
            <Form.Control.Feedback type="invalid">{erros.txt_proximos_passos}</Form.Control.Feedback>
            <Form.Text muted>{form.txt_proximos_passos.length}/1000 caracteres</Form.Text>
          </Form.Group>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={onHide} disabled={salvando}>
            Cancelar
          </Button>
          <Button type="submit" disabled={salvando}>
            {salvando ? 'Enviando...' : 'Salvar e Enviar Ata'}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
