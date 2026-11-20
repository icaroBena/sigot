import { useEffect, useState } from 'react';
import { Alert, Button, Card, Col, Container, Form, Row, Spinner } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';

import { api } from '../../api/client';
import { muralApi, type MinhaPublicacao } from '../../api/mural';

// UC_011 FA01: "Publicar no Mural Digital TCC2" (aluno aprovado em TCC2).
const MSG03 = 'Arquivo inválido: Envie imagens exclusivamente nos formatos .JPG ou .PNG com tamanho máximo de 5 MB.';
const ACEITOS = ['image/jpeg', 'image/png'];

function validar(arquivo: File | null) {
  if (!arquivo) return '';
  const extensaoOk = /\.(jpe?g|png)$/i.test(arquivo.name);
  return extensaoOk && ACEITOS.includes(arquivo.type) && arquivo.size <= 5 * 1024 * 1024 ? '' : MSG03;
}

export default function PublicarMuralPage() {
  const navigate = useNavigate();
  const [dados, setDados] = useState<MinhaPublicacao | null>(null);
  const [resumo, setResumo] = useState('');
  const [foto, setFoto] = useState<File | null>(null);
  const [banner, setBanner] = useState<File | null>(null);
  const [erro, setErro] = useState('');
  const [bloqueio, setBloqueio] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [salvando, setSalvando] = useState(false);

  useEffect(() => {
    muralApi
      .minha()
      .then((d) => { setDados(d); setResumo(d.txt_resumo_mural); })
      .catch((e) => setBloqueio(e.response?.data?.detail || 'Não foi possível carregar.')); // FE01 / MSG02
  }, []);

  async function publicar(evento: React.FormEvent) {
    evento.preventDefault();
    setErro('');
    const erroArquivo = validar(foto) || validar(banner);
    if (erroArquivo) return setErro(erroArquivo);
    if (!dados?.publicacao && (!foto || !banner)) return setErro('Envie a foto e o banner para a primeira publicação.');
    if (!resumo.trim()) return setErro('Insira o resumo técnico do seu TCC2.');

    try {
      setSalvando(true);
      const resposta = await muralApi.publicar(resumo.trim(), foto, banner);
      setSucesso(resposta.mensagem);
      setDados((d) => (d ? { ...d, publicacao: resposta.publicacao } : d));
      setFoto(null);
      setBanner(null);
    } catch (e: any) {
      const corpo = e.response?.data ?? {};
      setErro(corpo.detail || corpo.txt_resumo_mural?.[0] || 'Não foi possível publicar.');
    } finally {
      setSalvando(false);
    }
  }

  // Imagens já publicadas: rota autenticada -> busca via axios (JWT) como blob.
  const [atuais, setAtuais] = useState<{ foto: string; banner: string }>({ foto: '', banner: '' });
  const idPublicacao = dados?.publicacao?.id;
  useEffect(() => {
    if (!idPublicacao) return;
    const urls: string[] = [];
    (['foto', 'banner'] as const).forEach((tipo) => {
      api.get(`/mural/previa/${idPublicacao}/${tipo}/`, { responseType: 'blob' })
        .then((r) => {
          const url = URL.createObjectURL(r.data);
          urls.push(url);
          setAtuais((a) => ({ ...a, [tipo]: url }));
        })
        .catch(() => undefined);
    });
    return () => urls.forEach((u) => URL.revokeObjectURL(u));
  }, [idPublicacao, sucesso]);

  const previa = (arquivo: File | null, tipo: 'foto' | 'banner') =>
    arquivo ? URL.createObjectURL(arquivo) : atuais[tipo];

  return (
    <Container className="mt-4 mb-5" style={{ maxWidth: '56rem' }}>
      <div className="d-flex justify-content-between align-items-center mb-3">
        <h3 className="mb-0">Publicar no Mural Digital TCC2</h3>
        <Button variant="outline-secondary" onClick={() => navigate('/')}>Voltar</Button>
      </div>

      {bloqueio && <Alert variant="warning">{bloqueio}</Alert>}
      {!dados && !bloqueio && <Spinner animation="border" />}

      {dados && (
        <Form onSubmit={publicar}>
          {erro && <Alert variant="danger">{erro}</Alert>}
          {sucesso && <Alert variant="success">{sucesso} <Alert.Link href="/mural-tcc">Ver o mural</Alert.Link></Alert>}
          {dados.publicacao && !dados.publicacao.ind_publicado && (
            <Alert variant="info">Sua publicação está oculta pelo Professor da Disciplina.</Alert>
          )}

          <Card className="mb-3">
            <Card.Body className="small">
              <strong>{dados.titulo}</strong>{dados.subtitulo && `: ${dados.subtitulo}`}
              <div>{dados.curso} · Orientação: {dados.orientador}</div>
              <div className="text-muted">Título, curso e orientador vêm do cadastro do TCC (UC_003).</div>
            </Card.Body>
          </Card>

          <Row className="g-3 mb-3">
            <Col md={4}>
              <Form.Group controlId="foto">
                <Form.Label>Foto do concluinte {!dados.publicacao && '*'}</Form.Label>
                <Form.Control type="file" accept=".jpg,.jpeg,.png"
                  onChange={(e) => { const f = (e.target as HTMLInputElement).files?.[0] ?? null; setFoto(f); setErro(validar(f)); }} />
                <Form.Text muted>Envie sua foto acadêmica (.JPG/.PNG, até 5 MB)</Form.Text>
                {previa(foto, 'foto') && (
                  <img src={previa(foto, 'foto')} alt="Prévia da foto" className="d-block mt-2 rounded-circle" style={{ width: 96, height: 96, objectFit: 'cover' }} />
                )}
              </Form.Group>
            </Col>
            <Col md={8}>
              <Form.Group controlId="banner">
                <Form.Label>Imagem do banner {!dados.publicacao && '*'}</Form.Label>
                <Form.Control type="file" accept=".jpg,.jpeg,.png"
                  onChange={(e) => { const f = (e.target as HTMLInputElement).files?.[0] ?? null; setBanner(f); setErro(validar(f)); }} />
                <Form.Text muted>Envie a imagem do banner do TCC2 (16:9 ou vertical)</Form.Text>
                {previa(banner, 'banner') && (
                  <img src={previa(banner, 'banner')} alt="Prévia do banner" className="d-block mt-2 rounded" style={{ maxHeight: 160, maxWidth: '100%' }} />
                )}
              </Form.Group>
            </Col>
          </Row>

          <Form.Group className="mb-3" controlId="resumo">
            <Form.Label>Resumo técnico *</Form.Label>
            <Form.Control as="textarea" rows={6} maxLength={1500} value={resumo}
              placeholder="Insira o resumo técnico do seu TCC2..." onChange={(e) => setResumo(e.target.value)} />
            <Form.Text muted>{resumo.length}/1500 — escrito por você, sem geração automática (RN02).</Form.Text>
          </Form.Group>

          <Button type="submit" disabled={salvando}>{salvando ? 'Publicando...' : 'Publicar no Mural'}</Button>
        </Form>
      )}
    </Container>
  );
}
