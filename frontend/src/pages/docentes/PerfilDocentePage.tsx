import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, CloseButton, Col, Container, Form, InputGroup, Row, Spinner } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';

import { docentesApi } from '../../api/tccs';
import { MSG } from '../../messages';
import type { PerfilDocente } from '../../types/tcc';
import ImportarLattesCard from './ImportarLattesCard';

// UC_005 P1-P6: "Meu Perfil Acadêmico / Áreas de Orientação".
// Decisão de escopo 4: Lattes obrigatório. Pode ser digitado ou vir do XML
// exportado pelo próprio docente (ImportarLattesCard); a edição manual segue livre.
const REGEX_LATTES = /^(?:https?:\/\/)?(?:www\.)?lattes\.cnpq\.br\/\d{16}\/?$|^\d{16}$/;

const VAZIO: PerfilDocente = { titulacao: '', url_lattes: '', txt_linhas_pesquisa: '', areas: [] };

export default function PerfilDocentePage() {
  const navigate = useNavigate();

  const [perfil, setPerfil] = useState<PerfilDocente>(VAZIO);
  const [novaTag, setNovaTag] = useState('');
  const [carregando, setCarregando] = useState(true);
  const [salvando, setSalvando] = useState(false);
  const [erros, setErros] = useState<Partial<Record<keyof PerfilDocente, string>>>({});
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');

  useEffect(() => {
    docentesApi
      .meuPerfil()
      .then((dados) => setPerfil({ ...VAZIO, ...dados }))
      .catch((error) => setErro(error.response?.data?.detail || 'Não foi possível carregar o perfil.'))
      .finally(() => setCarregando(false));
  }, []);

  function adicionarTag() {
    const tag = novaTag.trim().replace(/\s+/g, ' ');
    if (!tag) return;
    if (!perfil.areas.some((a) => a.toLowerCase() === tag.toLowerCase())) {
      setPerfil({ ...perfil, areas: [...perfil.areas, tag] });
    }
    setNovaTag('');
    setErros({ ...erros, areas: undefined });
  }

  function removerTag(tag: string) {
    setPerfil({ ...perfil, areas: perfil.areas.filter((a) => a !== tag) });
  }

  async function salvar(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErro('');
    setSucesso('');

    const locais: typeof erros = {};
    if (!REGEX_LATTES.test(perfil.url_lattes.trim())) {
      locais.url_lattes = 'Informe o Currículo Lattes como link (lattes.cnpq.br/...) ou ID de 16 dígitos.';
    }
    if (perfil.areas.length === 0 && !perfil.txt_linhas_pesquisa.trim()) {
      locais.areas = MSG.perfil.MSG03; // FE02
    }
    if (Object.keys(locais).length) {
      setErros(locais);
      return;
    }

    try {
      setSalvando(true);
      const resposta = await docentesApi.salvarPerfil({
        ...perfil,
        url_lattes: perfil.url_lattes.trim(),
        txt_linhas_pesquisa: perfil.txt_linhas_pesquisa.trim(),
      });
      setPerfil({ ...VAZIO, ...resposta.perfil });
      setSucesso(resposta.mensagem);
      setErros({});
    } catch (error: any) {
      const data = error.response?.data ?? {};
      if (error.response?.status === 400) {
        const api: typeof erros = {};
        for (const [campo, mensagens] of Object.entries(data)) {
          api[campo as keyof PerfilDocente] = Array.isArray(mensagens) ? String(mensagens[0]) : String(mensagens);
        }
        setErros(api);
      } else {
        setErro(data.detail || 'Não foi possível salvar o perfil.');
      }
    } finally {
      setSalvando(false);
    }
  }

  return (
    <Container className="mt-4 mb-5">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h3>Meu Perfil Acadêmico</h3>
          <p className="text-muted mb-0">
            Áreas de orientação usadas na escolha de orientador pelos alunos.
          </p>
        </div>
        <Button variant="outline-secondary" onClick={() => navigate('/')}>
          Voltar
        </Button>
      </div>

      {erro && <Alert variant="danger">{erro}</Alert>}
      {sucesso && <Alert variant="success" dismissible onClose={() => setSucesso('')}>{sucesso}</Alert>}

      {carregando ? (
        <div className="text-center my-5"><Spinner animation="border" /></div>
      ) : (
        <>
        <ImportarLattesCard
          onImportado={(atualizado, mensagem, avisos) => {
            setPerfil({ ...VAZIO, ...atualizado });
            setErros({});
            setSucesso([mensagem, ...avisos].join(' '));
          }}
        />
        <Card>
          <Card.Body>
            {perfil.dt_importacao_lattes && (
              <p className="small text-muted">
                Última importação do Lattes: {new Date(perfil.dt_importacao_lattes).toLocaleString('pt-BR')}
              </p>
            )}
            {!perfil.url_lattes && (
              <Alert variant="warning">
                Sem o Currículo Lattes você não aparece na lista de orientadores.
              </Alert>
            )}

            <Form noValidate onSubmit={salvar}>
              <Row className="g-3">
                <Col md={4}>
                  <Form.Group controlId="titulacao">
                    <Form.Label>Titulação</Form.Label>
                    <Form.Control
                      maxLength={30}
                      placeholder="Ex.: Doutor, Mestre"
                      value={perfil.titulacao}
                      onChange={(e) => setPerfil({ ...perfil, titulacao: e.target.value })}
                    />
                  </Form.Group>
                </Col>

                <Col md={8}>
                  <Form.Group controlId="lattes">
                    <Form.Label>Currículo Lattes *</Form.Label>
                    <Form.Control
                      maxLength={255}
                      placeholder="http://lattes.cnpq.br/0000000000000000"
                      value={perfil.url_lattes}
                      onChange={(e) => {
                        setPerfil({ ...perfil, url_lattes: e.target.value });
                        setErros({ ...erros, url_lattes: undefined });
                      }}
                      isInvalid={!!erros.url_lattes}
                    />
                    <Form.Control.Feedback type="invalid">{erros.url_lattes}</Form.Control.Feedback>
                  </Form.Group>
                </Col>

                <Col md={12}>
                  <Form.Group controlId="tags">
                    <Form.Label>Áreas de interesse</Form.Label>
                    <InputGroup>
                      <Form.Control
                        maxLength={80}
                        placeholder="Adicione ou edite áreas de interesse..."
                        value={novaTag}
                        onChange={(e) => setNovaTag(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') {
                            e.preventDefault();
                            adicionarTag();
                          }
                        }}
                        isInvalid={!!erros.areas}
                      />
                      <Button variant="outline-primary" onClick={adicionarTag}>
                        Adicionar
                      </Button>
                    </InputGroup>
                    {erros.areas && <div className="invalid-feedback d-block">{erros.areas}</div>}

                    <div className="d-flex flex-wrap gap-2 mt-2">
                      {perfil.areas.map((tag) => (
                        <Badge key={tag} bg="light" text="dark" className="border d-flex align-items-center gap-1 fw-normal fs-6">
                          {tag}
                          <CloseButton aria-label={`Remover ${tag}`} onClick={() => removerTag(tag)} style={{ fontSize: '0.6rem' }} />
                        </Badge>
                      ))}
                    </div>
                  </Form.Group>
                </Col>

                <Col md={12}>
                  <Form.Group controlId="linhas">
                    <Form.Label>Linhas de pesquisa</Form.Label>
                    <Form.Control
                      as="textarea" rows={3} maxLength={500}
                      value={perfil.txt_linhas_pesquisa}
                      onChange={(e) => {
                        setPerfil({ ...perfil, txt_linhas_pesquisa: e.target.value });
                        setErros({ ...erros, areas: undefined });
                      }}
                    />
                    <Form.Text muted>{perfil.txt_linhas_pesquisa.length}/500 caracteres</Form.Text>
                  </Form.Group>
                </Col>
              </Row>

              <div className="mt-3">
                <Button type="submit" disabled={salvando}>
                  {salvando ? 'Salvando...' : 'Salvar Perfil de Orientação'}
                </Button>
              </div>
            </Form>
          </Card.Body>
        </Card>
        </>
      )}
    </Container>
  );
}
