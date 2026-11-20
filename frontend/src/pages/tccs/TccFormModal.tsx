import { useEffect, useState } from 'react';
import { Alert, Button, Col, Form, Modal, Row } from 'react-bootstrap';

import { docentesApi, tccsApi } from '../../api/tccs';
import { MSG } from '../../messages';
import type {
  MatriculaAtual,
  Modalidade,
  OrientadorAtivo,
  RespostaTcc,
  SituacaoArtigo,
  Tcc,
  TccPayload,
} from '../../types/tcc';
import OrientadorSelect from './OrientadorSelect';

// UC_003 - FA1 (Cadastrar) e FA2 (Alterar). Ao salvar, o backend executa o UC_004.
interface Props {
  show: boolean;
  tcc: Tcc | null; // null = cadastro
  matricula: MatriculaAtual;
  orientadorInicial?: number | null; // UC_005 A1.4: vindo do painel de Match
  onHide: () => void;
  onSalvo: (resposta: RespostaTcc) => void;
}

interface Formulario {
  txt_titulo: string;
  txt_subtitulo: string;
  txt_area_interesse: string;
  tp_modalidade: '' | Modalidade;
  st_artigo: SituacaoArtigo;
  txt_obs_artigo: string;
  url_link_artigo: string;
  cod_doi: string;
  txt_resumo: string;
  id_orientador: string;
  id_coorientador: string;
  ts_modificacao?: string;
}

type Erros = Partial<Record<keyof Formulario, string>>;

const REGEX_DOI = /^10\.\d{4,9}\/\S+$/;

function paraFormulario(tcc: Tcc | null): Formulario {
  return {
    txt_titulo: tcc?.txt_titulo ?? '',
    txt_subtitulo: tcc?.txt_subtitulo ?? '',
    txt_area_interesse: tcc?.txt_area_interesse ?? '',
    tp_modalidade: tcc?.tp_modalidade ?? '',
    st_artigo: tcc?.st_artigo ?? '',
    txt_obs_artigo: tcc?.txt_obs_artigo ?? '',
    url_link_artigo: tcc?.url_link_artigo ?? '',
    cod_doi: tcc?.cod_doi ?? '',
    txt_resumo: tcc?.txt_resumo ?? '',
    id_orientador: tcc?.orientador ? String(tcc.orientador.id) : '',
    id_coorientador: tcc?.coorientador ? String(tcc.coorientador.id) : '',
    ts_modificacao: tcc?.ts_modificacao,
  };
}

function urlValida(valor: string) {
  try {
    const url = new URL(valor);
    return url.protocol === 'http:' || url.protocol === 'https:';
  } catch {
    return false;
  }
}

// Validação no cliente (RNF01) — o backend revalida tudo.
function validar(f: Formulario, editando: boolean): Erros {
  const erros: Erros = {};

  if (!f.txt_titulo.trim()) erros.txt_titulo = 'Informe o título do TCC.';
  if (!f.txt_area_interesse.trim()) erros.txt_area_interesse = 'Informe a área de interesse/tema.';
  if (!editando && !f.id_orientador) erros.id_orientador = 'Selecione o professor orientador.';
  if (!f.tp_modalidade) erros.tp_modalidade = 'Selecione a modalidade.';

  if (f.tp_modalidade === 'ARTIGO' && !f.st_artigo) {
    erros.st_artigo = 'Selecione a classificação do artigo: "Artigo a submeter" ou "Artigo publicado".';
  }

  if (f.tp_modalidade === 'ARTIGO' && f.st_artigo === 'PUBLICADO') {
    if (!f.txt_obs_artigo.trim()) erros.txt_obs_artigo = MSG.tcc.M05;
    if (!urlValida(f.url_link_artigo.trim())) erros.url_link_artigo = MSG.tcc.M05;
    if (!REGEX_DOI.test(f.cod_doi.trim())) erros.cod_doi = MSG.tcc.M05;
  }

  if (f.id_coorientador && f.id_coorientador === f.id_orientador) {
    erros.id_coorientador = MSG.tcc.M06;
  }

  return erros;
}

export default function TccFormModal({ show, tcc, matricula, orientadorInicial, onHide, onSalvo }: Props) {
  const editando = tcc !== null;

  const [form, setForm] = useState<Formulario>(paraFormulario(tcc));
  const [erros, setErros] = useState<Erros>({});
  const [erro, setErro] = useState('');
  const [aviso, setAviso] = useState('');
  const [salvando, setSalvando] = useState(false);
  const [orientadores, setOrientadores] = useState<OrientadorAtivo[]>([]);

  useEffect(() => {
    if (!show) return;
    const inicial = paraFormulario(tcc);
    if (!tcc && orientadorInicial) inicial.id_orientador = String(orientadorInicial);
    setForm(inicial);
    setErros({});
    setErro('');
    setAviso('');
  }, [show, tcc, orientadorInicial]);

  // UC_004 P2: lista de docentes com carga; reordena pela área digitada.
  useEffect(() => {
    if (!show) return;

    const temporizador = setTimeout(() => {
      docentesApi
        .orientadoresAtivos({ area: form.txt_area_interesse, id_turma: matricula.id_turma })
        .then(setOrientadores)
        .catch(() => setErro('Não foi possível carregar a lista de orientadores.'));
    }, 400);

    return () => clearTimeout(temporizador);
  }, [show, form.txt_area_interesse, matricula.id_turma]);

  function alterar<K extends keyof Formulario>(campo: K, valor: Formulario[K]) {
    setForm((atual) => ({ ...atual, [campo]: valor }));
    setErros((atual) => ({ ...atual, [campo]: undefined }));
  }

  async function salvar(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErro('');
    setAviso('');

    const errosLocais = validar(form, editando);
    if (Object.keys(errosLocais).length > 0) {
      setErros(errosLocais);
      if (Object.values(errosLocais).includes(MSG.tcc.M05)) setErro(MSG.tcc.M05);
      return;
    }

    const dados: TccPayload = {
      txt_titulo: form.txt_titulo.trim(),
      txt_subtitulo: form.txt_subtitulo.trim(),
      txt_area_interesse: form.txt_area_interesse.trim(),
      tp_modalidade: form.tp_modalidade as Modalidade,
      st_artigo: form.tp_modalidade === 'ARTIGO' ? form.st_artigo : '',
      txt_obs_artigo: form.txt_obs_artigo.trim(),
      url_link_artigo: form.url_link_artigo.trim(),
      cod_doi: form.cod_doi.trim(),
      txt_resumo: form.txt_resumo.trim(),
      id_coorientador: form.id_coorientador ? Number(form.id_coorientador) : null,
    };

    try {
      setSalvando(true);

      const resposta = editando
        ? await tccsApi.atualizar(tcc.id, { ...dados, ts_modificacao: form.ts_modificacao })
        : await tccsApi.criar({ ...dados, id_orientador: Number(form.id_orientador) });

      onSalvo(resposta);
    } catch (error: any) {
      const status = error.response?.status;
      const data = error.response?.data ?? {};

      if (status === 409 && editando && !data.campo) {
        // FE03: M07 e recarrega os dados.
        try {
          const atual = await tccsApi.obter(tcc.id);
          setForm(paraFormulario(atual));
        } catch {
          // mantém o formulário
        }
        setAviso(data.detail);
      } else if (data.campo) {
        // 422 com campo (ex.: MSG05 do UC_004).
        setErros({ [data.campo]: data.detail } as Erros);
      } else if (status === 400 && typeof data === 'object') {
        const errosApi: Erros = {};
        for (const [campo, mensagens] of Object.entries(data)) {
          errosApi[campo as keyof Formulario] = Array.isArray(mensagens)
            ? String(mensagens[0])
            : String(mensagens);
        }
        setErros(errosApi);
        if (Object.values(errosApi).includes(MSG.tcc.M05)) setErro(MSG.tcc.M05);
      } else {
        setErro(data.detail || 'Não foi possível salvar os dados do TCC.');
      }
    } finally {
      setSalvando(false);
    }
  }

  const ehArtigo = form.tp_modalidade === 'ARTIGO';
  const ehPublicado = ehArtigo && form.st_artigo === 'PUBLICADO';
  const idOrientadorAtual = editando ? String(tcc.orientador?.id ?? '') : form.id_orientador;

  return (
    <Modal show={show} onHide={() => !salvando && onHide()} centered size="lg" backdrop="static">
      <Form noValidate onSubmit={salvar}>
        <Modal.Header closeButton={!salvando}>
          <Modal.Title>{editando ? 'Atualizar Dados do TCC' : 'Cadastrar Dados do TCC'}</Modal.Title>
        </Modal.Header>

        <Modal.Body>
          {erro && <Alert variant="danger">{erro}</Alert>}
          {aviso && <Alert variant="warning">{aviso}</Alert>}

          <Row className="g-3">
            <Col md={4}>
              <Form.Group controlId="nivel">
                <Form.Label>Nível (herdado da turma)</Form.Label>
                <Form.Control value={matricula.nivel_tcc} readOnly disabled />
              </Form.Group>
            </Col>

            <Col md={8}>
              <Form.Group controlId="titulo">
                <Form.Label>Título *</Form.Label>
                <Form.Control
                  maxLength={200}
                  value={form.txt_titulo}
                  onChange={(e) => alterar('txt_titulo', e.target.value)}
                  isInvalid={!!erros.txt_titulo}
                />
                <Form.Control.Feedback type="invalid">{erros.txt_titulo}</Form.Control.Feedback>
              </Form.Group>
            </Col>

            <Col md={12}>
              <Form.Group controlId="subtitulo">
                <Form.Label>Subtítulo</Form.Label>
                <Form.Control
                  maxLength={200}
                  value={form.txt_subtitulo}
                  onChange={(e) => alterar('txt_subtitulo', e.target.value)}
                />
              </Form.Group>
            </Col>

            <Col md={12}>
              <Form.Group controlId="area">
                <Form.Label>Área de interesse/tema *</Form.Label>
                <Form.Control
                  maxLength={200}
                  placeholder="Ex.: Engenharia de Software, Inteligência Artificial"
                  value={form.txt_area_interesse}
                  onChange={(e) => alterar('txt_area_interesse', e.target.value)}
                  isInvalid={!!erros.txt_area_interesse}
                />
                <Form.Text muted>
                  Separe as áreas por vírgula. Os orientadores com áreas em comum aparecem primeiro.
                </Form.Text>
                <Form.Control.Feedback type="invalid">{erros.txt_area_interesse}</Form.Control.Feedback>
              </Form.Group>
            </Col>

            <Col md={6}>
              {editando ? (
                <Form.Group controlId="orientador">
                  <Form.Label>Orientador</Form.Label>
                  <Form.Control value={tcc.orientador?.nome ?? 'Não informado'} readOnly disabled />
                  <Form.Text muted>A troca de orientador é feita pelo Professor da Disciplina.</Form.Text>
                </Form.Group>
              ) : (
                <OrientadorSelect
                  id="orientador"
                  label="Orientador *"
                  placeholder="Selecione o Professor Orientador"
                  orientadores={orientadores}
                  value={form.id_orientador}
                  onChange={(v) => alterar('id_orientador', v)}
                  mostrarAlerta
                  mostrarAfinidade
                  erro={erros.id_orientador}
                />
              )}
            </Col>

            <Col md={6}>
              <OrientadorSelect
                id="coorientador"
                label="Coorientador"
                placeholder="Selecione o Coorientador (Opcional)"
                orientadores={orientadores}
                value={form.id_coorientador}
                onChange={(v) => alterar('id_coorientador', v)}
                excluirIds={idOrientadorAtual ? [Number(idOrientadorAtual)] : []}
                erro={erros.id_coorientador}
              />
            </Col>

            <Col md={6}>
              <Form.Group>
                <Form.Label>Modalidade *</Form.Label>
                <div>
                  <Form.Check
                    inline type="radio" id="mod-monografia" name="tp_modalidade" label="Monografia"
                    checked={form.tp_modalidade === 'MONOGRAFIA'}
                    onChange={() => alterar('tp_modalidade', 'MONOGRAFIA')}
                    isInvalid={!!erros.tp_modalidade}
                  />
                  <Form.Check
                    inline type="radio" id="mod-artigo" name="tp_modalidade" label="Artigo"
                    checked={form.tp_modalidade === 'ARTIGO'}
                    onChange={() => alterar('tp_modalidade', 'ARTIGO')}
                    isInvalid={!!erros.tp_modalidade}
                  />
                </div>
                {erros.tp_modalidade && <div className="invalid-feedback d-block">{erros.tp_modalidade}</div>}
              </Form.Group>
            </Col>

            {ehArtigo && (
              <Col md={6}>
                <Form.Group>
                  <Form.Label>Classificação do artigo *</Form.Label>
                  <div>
                    <Form.Check
                      inline type="radio" id="art-submeter" name="st_artigo" label="Artigo a submeter"
                      checked={form.st_artigo === 'A_SUBMETER'}
                      onChange={() => alterar('st_artigo', 'A_SUBMETER')}
                      isInvalid={!!erros.st_artigo}
                    />
                    <Form.Check
                      inline type="radio" id="art-publicado" name="st_artigo" label="Artigo publicado"
                      checked={form.st_artigo === 'PUBLICADO'}
                      onChange={() => alterar('st_artigo', 'PUBLICADO')}
                      isInvalid={!!erros.st_artigo}
                    />
                  </div>
                  {erros.st_artigo && <div className="invalid-feedback d-block">{erros.st_artigo}</div>}
                </Form.Group>
              </Col>
            )}

            {ehPublicado && (
              <>
                <Col md={12}>
                  <Form.Group controlId="obs">
                    <Form.Label>Observações (periódico/evento) *</Form.Label>
                    <Form.Control
                      as="textarea" rows={2} maxLength={500}
                      value={form.txt_obs_artigo}
                      onChange={(e) => alterar('txt_obs_artigo', e.target.value)}
                      isInvalid={!!erros.txt_obs_artigo}
                    />
                  </Form.Group>
                </Col>
                <Col md={7}>
                  <Form.Group controlId="url">
                    <Form.Label>Link/URL do artigo *</Form.Label>
                    <Form.Control
                      type="url" maxLength={255} placeholder="https://..."
                      value={form.url_link_artigo}
                      onChange={(e) => alterar('url_link_artigo', e.target.value)}
                      isInvalid={!!erros.url_link_artigo}
                    />
                  </Form.Group>
                </Col>
                <Col md={5}>
                  <Form.Group controlId="doi">
                    <Form.Label>DOI *</Form.Label>
                    <Form.Control
                      maxLength={100} placeholder="10.xxxx/..."
                      value={form.cod_doi}
                      onChange={(e) => alterar('cod_doi', e.target.value)}
                      isInvalid={!!erros.cod_doi}
                    />
                  </Form.Group>
                </Col>
              </>
            )}

            <Col md={12}>
              <Form.Group controlId="resumo">
                <Form.Label>Resumo para o mural</Form.Label>
                <Form.Control
                  as="textarea" rows={4} maxLength={1500}
                  placeholder="Resumo de 150 a 200 palavras (opcional)."
                  value={form.txt_resumo}
                  onChange={(e) => alterar('txt_resumo', e.target.value)}
                />
                <Form.Text muted>{form.txt_resumo.length}/1500 caracteres</Form.Text>
              </Form.Group>
            </Col>
          </Row>
        </Modal.Body>

        <Modal.Footer>
          <Button variant="secondary" onClick={onHide} disabled={salvando}>
            Cancelar
          </Button>
          <Button type="submit" variant="primary" disabled={salvando}>
            {salvando ? 'Salvando...' : editando ? 'Salvar Alterações' : 'Salvar Dados do TCC'}
          </Button>
        </Modal.Footer>
      </Form>
    </Modal>
  );
}
