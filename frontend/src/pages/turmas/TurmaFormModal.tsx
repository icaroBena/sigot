import { useEffect, useState } from 'react';
import { Alert, Button, Col, Form, Modal, Row } from 'react-bootstrap';

import { turmasApi } from '../../api/turmas';
import type { Curso } from '../../types/auth';
import type { Docente, Turma, TurmaPayload } from '../../types/turma';

// UC_001 - FA1 (Cadastrar) e FA2 (Alterar).
interface Props {
  show: boolean;
  turma: Turma | null; // null = Nova Turma
  cursos: Curso[];
  docentes: Docente[];
  idUsuario: number;
  onHide: () => void;
  onSalvo: (mensagem: string, turma: Turma) => void;
}

interface Formulario {
  ano_letivo: string;
  periodo_letivo: string;
  cod_turma: string;
  id_curso: string;
  id_docente_resp: string;
  ind_nivel_tcc: '' | 'TCC1' | 'TCC2';
  dt_limite_notas: string; // decisão de escopo 7; usada pelo UC_008
  dt_inicio_letivo: string; // UC_006 RN01
  dt_fim_letivo: string;
  ts_modificacao?: string;
}

type ErrosCampos = Partial<Record<keyof Formulario, string>>;

function paraFormulario(turma: Turma | null, idUsuario: number): Formulario {
  if (!turma) {
    return {
      ano_letivo: String(new Date().getFullYear()),
      periodo_letivo: '',
      cod_turma: '',
      id_curso: '',
      id_docente_resp: String(idUsuario),
      ind_nivel_tcc: '',
      dt_limite_notas: '',
      dt_inicio_letivo: '',
      dt_fim_letivo: '',
    };
  }

  return {
    ano_letivo: String(turma.ano_letivo),
    periodo_letivo: String(turma.periodo_letivo),
    cod_turma: turma.cod_turma,
    id_curso: String(turma.id_curso),
    id_docente_resp: String(turma.id_docente_resp),
    ind_nivel_tcc: turma.ind_nivel_tcc,
    dt_limite_notas: turma.dt_limite_notas ?? '',
    dt_inicio_letivo: turma.dt_inicio_letivo ?? '',
    dt_fim_letivo: turma.dt_fim_letivo ?? '',
    ts_modificacao: turma.ts_modificacao,
  };
}

// Validação local só para dar rapidez; a regra de verdade está no backend.
function validar(f: Formulario): ErrosCampos {
  const erros: ErrosCampos = {};

  if (!/^\d{4}$/.test(f.ano_letivo)) erros.ano_letivo = 'Informe o ano no formato AAAA.';
  if (!f.periodo_letivo) erros.periodo_letivo = 'Selecione o período letivo.';
  if (!f.cod_turma.trim()) erros.cod_turma = 'Informe o código da turma.';
  if (!f.id_curso) erros.id_curso = 'Selecione o curso associado.';
  if (!f.id_docente_resp) erros.id_docente_resp = 'Selecione o professor responsável.';
  if (!f.ind_nivel_tcc) erros.ind_nivel_tcc = 'Selecione o nível da disciplina.';

  return erros;
}

export default function TurmaFormModal({
  show,
  turma,
  cursos,
  docentes,
  idUsuario,
  onHide,
  onSalvo,
}: Props) {
  const editando = turma !== null;
  // RN04: com estudantes matriculados o nível fica bloqueado.
  const [nivelBloqueado, setNivelBloqueado] = useState(false);

  const [form, setForm] = useState<Formulario>(paraFormulario(turma, idUsuario));
  const [codigoAcesso, setCodigoAcesso] = useState('');
  const [erros, setErros] = useState<ErrosCampos>({});
  const [erro, setErro] = useState('');
  const [aviso, setAviso] = useState('');
  const [salvando, setSalvando] = useState(false);

  // Sempre que o modal abre, recarrega os dados do formulário.
  useEffect(() => {
    if (!show) return;

    setForm(paraFormulario(turma, idUsuario));
    setCodigoAcesso(turma?.cod_acesso_classroom ?? '');
    setNivelBloqueado(!!turma && turma.qtd_matriculados > 0);
    setErros({});
    setErro('');
    setAviso('');
  }, [show, turma, idUsuario]);

  function alterar<K extends keyof Formulario>(campo: K, valor: Formulario[K]) {
    setForm((atual) => ({ ...atual, [campo]: valor }));
    setErros((atual) => ({ ...atual, [campo]: undefined }));
  }

  // FE04: recarrega a turma do banco e mostra M08.
  async function recarregarAposConflito(mensagem: string) {
    if (!turma) return;

    try {
      const atual = await turmasApi.obter(turma.id);
      setForm(paraFormulario(atual, idUsuario));
      setCodigoAcesso(atual.cod_acesso_classroom);
      setNivelBloqueado(atual.qtd_matriculados > 0);
    } catch {
      // Se nem a recarga funcionar, mantém o formulário e mostra o erro.
    }

    setAviso(mensagem);
  }

  async function salvar(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErro('');
    setAviso('');

    const errosLocais = validar(form);
    if (Object.keys(errosLocais).length > 0) {
      setErros(errosLocais);
      return;
    }

    const dados: TurmaPayload = {
      ano_letivo: Number(form.ano_letivo),
      periodo_letivo: Number(form.periodo_letivo),
      cod_turma: form.cod_turma.trim().toUpperCase(),
      id_curso: Number(form.id_curso),
      id_docente_resp: Number(form.id_docente_resp),
      ind_nivel_tcc: form.ind_nivel_tcc as 'TCC1' | 'TCC2',
      dt_limite_notas: form.dt_limite_notas || null,
      dt_inicio_letivo: form.dt_inicio_letivo || null,
      dt_fim_letivo: form.dt_fim_letivo || null,
    };

    try {
      setSalvando(true);

      const resposta = editando
        ? await turmasApi.atualizar(turma.id, {
            ...dados,
            ts_modificacao: form.ts_modificacao,
          })
        : await turmasApi.criar(dados);

      onSalvo(resposta.mensagem, resposta.turma);
    } catch (error: any) {
      const status = error.response?.status;
      const data = error.response?.data ?? {};

      if (status === 409 && data.campo) {
        // FE01: duplicidade (M05), destaca o campo indicado.
        setErros({ [data.campo]: data.detail } as ErrosCampos);
      } else if (status === 409 && editando) {
        // FE04: concorrência (M08).
        await recarregarAposConflito(data.detail);
      } else if (status === 400 && typeof data === 'object') {
        // Erros de campo do serializer: { campo: ['mensagem'] }.
        const errosApi: ErrosCampos = {};
        for (const [campo, mensagens] of Object.entries(data)) {
          errosApi[campo as keyof Formulario] = Array.isArray(mensagens)
            ? String(mensagens[0])
            : String(mensagens);
        }
        setErros(errosApi);
      } else {
        // FE02 (M06, 422), 403 e outros.
        setErro(data.detail || 'Não foi possível salvar a turma.');
      }
    } finally {
      setSalvando(false);
    }
  }

  return (
    <Modal show={show} onHide={() => !salvando && onHide()} centered size="lg">
      <Form noValidate onSubmit={salvar}>
        <Modal.Header closeButton={!salvando}>
          <Modal.Title>{editando ? 'Editar Turma' : 'Nova Turma'}</Modal.Title>
        </Modal.Header>

        <Modal.Body>
          {erro && <Alert variant="danger">{erro}</Alert>}
          {aviso && <Alert variant="warning">{aviso}</Alert>}

          <Row className="g-3">
            {editando && (
              <Col md={4}>
                <Form.Group>
                  <Form.Label>ID da turma</Form.Label>
                  <Form.Control value={turma.id} readOnly plaintext />
                </Form.Group>
              </Col>
            )}

            <Col md={editando ? 4 : 6}>
              <Form.Group>
                <Form.Label>Ano letivo *</Form.Label>
                <Form.Control
                  inputMode="numeric"
                  maxLength={4}
                  placeholder="AAAA"
                  value={form.ano_letivo}
                  onChange={(e) =>
                    alterar('ano_letivo', e.target.value.replace(/\D/g, ''))
                  }
                  isInvalid={!!erros.ano_letivo}
                />
                <Form.Control.Feedback type="invalid">
                  {erros.ano_letivo}
                </Form.Control.Feedback>
              </Form.Group>
            </Col>

            <Col md={editando ? 4 : 6}>
              <Form.Group>
                <Form.Label>Período letivo *</Form.Label>
                <Form.Select
                  value={form.periodo_letivo}
                  onChange={(e) => alterar('periodo_letivo', e.target.value)}
                  isInvalid={!!erros.periodo_letivo}
                >
                  <option value="">Selecione...</option>
                  <option value="1">1º Semestre</option>
                  <option value="2">2º Semestre</option>
                </Form.Select>
                <Form.Control.Feedback type="invalid">
                  {erros.periodo_letivo}
                </Form.Control.Feedback>
              </Form.Group>
            </Col>

            <Col md={6}>
              <Form.Group>
                <Form.Label>Código da turma *</Form.Label>
                <Form.Control
                  maxLength={20}
                  value={form.cod_turma}
                  onChange={(e) => alterar('cod_turma', e.target.value)}
                  isInvalid={!!erros.cod_turma}
                />
                <Form.Control.Feedback type="invalid">
                  {erros.cod_turma}
                </Form.Control.Feedback>
              </Form.Group>
            </Col>

            <Col md={6}>
              <Form.Group>
                <Form.Label>Curso associado *</Form.Label>
                <Form.Select
                  value={form.id_curso}
                  onChange={(e) => alterar('id_curso', e.target.value)}
                  isInvalid={!!erros.id_curso}
                >
                  <option value="">Selecione...</option>
                  {cursos.map((curso) => (
                    <option key={curso.id} value={curso.id}>
                      {curso.sigla} - {curso.nome}
                    </option>
                  ))}
                </Form.Select>
                <Form.Control.Feedback type="invalid">
                  {erros.id_curso}
                </Form.Control.Feedback>
              </Form.Group>
            </Col>

            <Col md={6}>
              <Form.Group>
                <Form.Label>Professor responsável *</Form.Label>
                <Form.Select
                  value={form.id_docente_resp}
                  onChange={(e) => alterar('id_docente_resp', e.target.value)}
                  isInvalid={!!erros.id_docente_resp}
                >
                  <option value="">Selecione...</option>
                  {docentes.map((docente) => (
                    <option key={docente.id} value={docente.id}>
                      {docente.nome} ({docente.email})
                    </option>
                  ))}
                </Form.Select>
                <Form.Control.Feedback type="invalid">
                  {erros.id_docente_resp}
                </Form.Control.Feedback>
                {form.id_docente_resp !== String(idUsuario) && (
                  <Form.Text className="text-warning">
                    Somente o professor responsável vê e gerencia a turma.
                  </Form.Text>
                )}
              </Form.Group>
            </Col>

            <Col md={6}>
              <Form.Group>
                <Form.Label>Nível da disciplina *</Form.Label>
                <div>
                  {(['TCC1', 'TCC2'] as const).map((nivel) => (
                    <Form.Check
                      key={nivel}
                      inline
                      type="radio"
                      id={`nivel-${nivel}`}
                      name="ind_nivel_tcc"
                      label={nivel}
                      checked={form.ind_nivel_tcc === nivel}
                      disabled={nivelBloqueado}
                      onChange={() => alterar('ind_nivel_tcc', nivel)}
                      isInvalid={!!erros.ind_nivel_tcc}
                    />
                  ))}
                </div>
                {erros.ind_nivel_tcc && (
                  <div className="invalid-feedback d-block">
                    {erros.ind_nivel_tcc}
                  </div>
                )}
                {nivelBloqueado && (
                  <Form.Text muted>
                    A turma já possui estudantes matriculados; o nível não pode ser alterado.
                  </Form.Text>
                )}
              </Form.Group>
            </Col>

            <Col md={6}>
              <Form.Group controlId="dt-inicio-letivo">
                <Form.Label>Início do período letivo</Form.Label>
                <Form.Control
                  type="date"
                  value={form.dt_inicio_letivo}
                  onChange={(e) => alterar('dt_inicio_letivo', e.target.value)}
                  isInvalid={!!erros.dt_inicio_letivo}
                />
                <Form.Control.Feedback type="invalid">{erros.dt_inicio_letivo}</Form.Control.Feedback>
              </Form.Group>
            </Col>

            <Col md={6}>
              <Form.Group controlId="dt-fim-letivo">
                <Form.Label>Fim do período letivo</Form.Label>
                <Form.Control
                  type="date"
                  value={form.dt_fim_letivo}
                  onChange={(e) => alterar('dt_fim_letivo', e.target.value)}
                  isInvalid={!!erros.dt_fim_letivo}
                />
                <Form.Control.Feedback type="invalid">{erros.dt_fim_letivo}</Form.Control.Feedback>
                <Form.Text muted>As atas de reunião precisam estar dentro deste período.</Form.Text>
              </Form.Group>
            </Col>

            <Col md={6}>
              <Form.Group controlId="dt-limite-notas">
                <Form.Label>Data final de lançamento de notas</Form.Label>
                <Form.Control
                  type="date"
                  value={form.dt_limite_notas}
                  onChange={(e) => alterar('dt_limite_notas', e.target.value)}
                  isInvalid={!!erros.dt_limite_notas}
                />
                <Form.Control.Feedback type="invalid">
                  {erros.dt_limite_notas}
                </Form.Control.Feedback>
                <Form.Text muted>
                  Necessária para agendar bancas (TCC2: defesa até 15 dias antes).
                </Form.Text>
              </Form.Group>
            </Col>

            {editando && (
              <Col md={6}>
                <Form.Group>
                  <Form.Label>Código de acesso</Form.Label>
                  <Form.Control value={codigoAcesso} readOnly />
                </Form.Group>
              </Col>
            )}
          </Row>
        </Modal.Body>

        <Modal.Footer>
          <Button variant="secondary" onClick={onHide} disabled={salvando}>
            Cancelar
          </Button>
          <Button type="submit" variant="primary" disabled={salvando}>
            {salvando
              ? 'Salvando...'
              : editando
                ? 'Salvar Alterações'
                : 'Salvar Turma'}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
