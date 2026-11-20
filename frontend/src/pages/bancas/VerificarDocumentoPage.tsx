import { useEffect, useState } from 'react';
import { Alert, Button, Card, Container, Form, Spinner, Table } from 'react-bootstrap';
import { useParams } from 'react-router-dom';

import { documentosApi } from '../../api/bancas';
import type { VerificacaoDocumento } from '../../types/banca';

// UC_009: página pública de autenticidade (código impresso no rodapé do PDF).
function data(iso: string) {
  return new Date(iso.length === 10 ? `${iso}T12:00:00` : iso).toLocaleDateString('pt-BR');
}

export default function VerificarDocumentoPage() {
  const { codigo = '' } = useParams<{ codigo: string }>();
  const [doc, setDoc] = useState<VerificacaoDocumento | null>(null);
  const [erro, setErro] = useState('');
  const [arquivo, setArquivo] = useState<File | null>(null);
  const [autentico, setAutentico] = useState<boolean | null>(null);

  useEffect(() => {
    documentosApi.verificar(codigo).then(setDoc).catch(() => setErro('Documento não encontrado para este código.'));
  }, [codigo]);

  async function conferir() {
    if (!arquivo) return;
    try {
      setAutentico((await documentosApi.conferirArquivo(codigo, arquivo)).autentico);
    } catch {
      setErro('Não foi possível conferir o arquivo.');
    }
  }

  return (
    <Container className="py-4" style={{ maxWidth: '44rem' }}>
      <h4>Verificação de documento — SIGOT</h4>
      {erro && <Alert variant="danger">{erro}</Alert>}
      {!doc && !erro && <Spinner animation="border" />}

      {doc && (
        <>
          <Alert variant="success">Documento emitido pelo SIGOT (UEA/EST).</Alert>
          <Card className="mb-3">
            <Card.Body className="p-0">
              <Table className="mb-0" size="sm">
                <tbody>
                  <tr><th>Código</th><td>{doc.cod_verificacao}</td></tr>
                  <tr><th>Tipo</th><td>{doc.tipo}</td></tr>
                  <tr><th>Emitido em</th><td>{new Date(doc.dt_emissao).toLocaleString('pt-BR')}</td></tr>
                  <tr><th>Discente</th><td>{doc.aluno}</td></tr>
                  <tr><th>Trabalho</th><td>{doc.titulo}</td></tr>
                  <tr><th>Defesa</th><td>{data(doc.dt_defesa)}</td></tr>
                  {doc.resultado && <tr><th>Resultado</th><td>{doc.resultado} (média {doc.vl_media_final})</td></tr>}
                  {doc.participante && <tr><th>Participante</th><td>{doc.participante} — {doc.papel}</td></tr>}
                  <tr><th>SHA-256</th><td className="text-break small">{doc.hash_sha256}</td></tr>
                </tbody>
              </Table>
            </Card.Body>
          </Card>

          <Card>
            <Card.Body>
              <Card.Title as="h6">Conferir se o PDF que você tem é o original</Card.Title>
              <div className="d-flex flex-wrap gap-2">
                <Form.Control type="file" accept="application/pdf" style={{ maxWidth: '22rem' }}
                  onChange={(e) => { setArquivo((e.target as HTMLInputElement).files?.[0] ?? null); setAutentico(null); }} />
                <Button onClick={conferir} disabled={!arquivo}>Conferir</Button>
              </div>
              {autentico === true && <Alert variant="success" className="mt-3 mb-0">Arquivo autêntico: idêntico ao emitido.</Alert>}
              {autentico === false && <Alert variant="danger" className="mt-3 mb-0">O arquivo NÃO corresponde ao documento emitido (foi alterado ou é outro).</Alert>}
            </Card.Body>
          </Card>
        </>
      )}
    </Container>
  );
}
