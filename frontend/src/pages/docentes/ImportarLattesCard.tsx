import { useState } from 'react';
import { Alert, Badge, Button, Card, Form, ListGroup } from 'react-bootstrap';

import { docentesApi } from '../../api/tccs';
import type { PerfilDocente, PreviaLattes } from '../../types/tcc';

// UC_005 P3-P6: importar o XML exportado da Plataforma Lattes.
// Fluxo: escolher arquivo -> prévia (nada é gravado) -> confirmar.
interface Props {
  onImportado: (perfil: PerfilDocente, mensagem: string, avisos: string[]) => void;
}

export default function ImportarLattesCard({ onImportado }: Props) {
  const [arquivo, setArquivo] = useState<File | null>(null);
  const [previa, setPrevia] = useState<PreviaLattes | null>(null);
  const [areasEscolhidas, setAreasEscolhidas] = useState<string[]>([]);
  const [erro, setErro] = useState('');
  const [processando, setProcessando] = useState(false);

  function tratarErro(error: any) {
    const data = error.response?.data ?? {};
    // FE01: MSG02 + motivo; os campos manuais continuam liberados.
    setErro([data.detail, data.motivo].filter(Boolean).join(' Motivo: ') || 'Não foi possível ler o arquivo.');
  }

  async function verPrevia() {
    if (!arquivo) {
      setErro('Selecione o arquivo XML (ou .zip) exportado da Plataforma Lattes.');
      return;
    }
    try {
      setProcessando(true);
      setErro('');
      const dados = await docentesApi.lattesPrevia(arquivo);
      setPrevia(dados);
      setAreasEscolhidas(dados.mudancas.areas_novas);
    } catch (error) {
      setPrevia(null);
      tratarErro(error);
    } finally {
      setProcessando(false);
    }
  }

  async function confirmar() {
    if (!arquivo) return;
    try {
      setProcessando(true);
      setErro('');
      const resposta = await docentesApi.lattesConfirmar(arquivo, areasEscolhidas);
      onImportado(resposta.perfil, resposta.mensagem, resposta.avisos);
      setPrevia(null);
      setArquivo(null);
    } catch (error) {
      tratarErro(error);
    } finally {
      setProcessando(false);
    }
  }

  function alternarArea(area: string) {
    setAreasEscolhidas((atual) => (atual.includes(area) ? atual.filter((a) => a !== area) : [...atual, area]));
  }

  const m = previa?.mudancas;
  const e = previa?.extraido;

  return (
    <Card className="mb-4">
      <Card.Body>
        <Card.Title>Importar do Currículo Lattes</Card.Title>
        <Card.Text className="text-muted small">
          Na Plataforma Lattes, abra seu currículo e use a opção de exportar em <strong>XML</strong>.
          Envie o arquivo (.zip ou .xml) aqui. Nada do que você já cadastrou será apagado.
        </Card.Text>

        {erro && <Alert variant="warning">{erro}</Alert>}

        <div className="d-flex flex-wrap gap-2 align-items-start">
          <Form.Control
            type="file"
            accept=".xml,.zip,application/xml,text/xml,application/zip"
            style={{ maxWidth: '24rem' }}
            onChange={(ev) => {
              const input = ev.target as HTMLInputElement;
              setArquivo(input.files?.[0] ?? null);
              setPrevia(null);
              setErro('');
            }}
          />
          <Button variant="outline-primary" onClick={verPrevia} disabled={!arquivo || processando}>
            {processando && !previa ? 'Lendo...' : 'Importar Áreas do Lattes'}
          </Button>
        </div>

        {previa && m && e && (
          <div className="mt-3 border rounded p-3 bg-body-tertiary">
            <h6 className="mb-2">Prévia — confira antes de confirmar</h6>
            <p className="mb-2 small">
              <strong>{e.nome}</strong>
              {e.id_lattes && <> · ID Lattes {e.id_lattes}</>}
              {' · '}{e.total_artigos} artigo(s) · {e.total_projetos} projeto(s) de pesquisa
            </p>

            {m.avisos.map((aviso) => (
              <Alert key={aviso} variant="info" className="py-2 small">{aviso}</Alert>
            ))}

            <ListGroup className="mb-3 small">
              <ListGroup.Item>
                <strong>Titulação:</strong>{' '}
                {m.titulacao.muda ? <>{m.titulacao.atual || '(vazia)'} → <Badge bg="success">{m.titulacao.nova}</Badge></> : <>mantida ({m.titulacao.atual || '—'})</>}
              </ListGroup.Item>
              <ListGroup.Item>
                <strong>Lattes:</strong>{' '}
                {m.url_lattes.muda ? <Badge bg="success">{m.url_lattes.nova}</Badge> : <>mantido</>}
              </ListGroup.Item>
              <ListGroup.Item>
                <strong>Linhas de pesquisa novas:</strong>{' '}
                {m.linhas_novas.length ? m.linhas_novas.join('; ') : 'nenhuma'}
              </ListGroup.Item>
              <ListGroup.Item>
                <strong>Formação:</strong>
                <ul className="mb-0">
                  {e.formacao.map((f, i) => (
                    <li key={i}>
                      {f.nivel} em {f.curso} — {f.instituicao}
                      {f.concluido ? ` (${f.ano_conclusao ?? 'concluído'})` : ' (em andamento)'}
                    </li>
                  ))}
                </ul>
              </ListGroup.Item>
            </ListGroup>

            <div className="mb-3">
              <strong className="small">Áreas de atuação novas (desmarque as que não quiser):</strong>
              {m.areas_novas.length === 0 ? (
                <p className="small text-muted mb-0">Nenhuma área nova — todas já estão no seu perfil.</p>
              ) : (
                <div className="d-flex flex-wrap gap-3 mt-1">
                  {m.areas_novas.map((area) => (
                    <Form.Check
                      key={area}
                      id={`area-${area}`}
                      label={area}
                      checked={areasEscolhidas.includes(area)}
                      onChange={() => alternarArea(area)}
                    />
                  ))}
                </div>
              )}
            </div>

            <div className="d-flex gap-2">
              <Button onClick={confirmar} disabled={processando}>
                {processando ? 'Importando...' : 'Confirmar importação'}
              </Button>
              <Button variant="outline-secondary" onClick={() => setPrevia(null)} disabled={processando}>
                Cancelar
              </Button>
            </div>
          </div>
        )}
      </Card.Body>
    </Card>
  );
}
