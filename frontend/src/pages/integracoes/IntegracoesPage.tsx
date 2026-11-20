import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Container, Spinner } from 'react-bootstrap';
import { useNavigate, useSearchParams } from 'react-router-dom';

import { googleApi, type StatusGoogle } from '../../api/google';

// UC_008: conectar a conta Google para receber as bancas direto na agenda.
// Sem conexão, tudo continua funcionando com o convite .ics dos e-mails.
export default function IntegracoesPage() {
  const navigate = useNavigate();
  const [parametros, setParametros] = useSearchParams();

  const [status, setStatus] = useState<StatusGoogle | null>(null);
  const [processando, setProcessando] = useState(false);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');

  async function carregar() {
    try {
      setStatus(await googleApi.status());
    } catch {
      setErro('Não foi possível consultar a integração.');
    }
  }

  useEffect(() => {
    // Retorno do Google (/integracoes?google=conectado|erro).
    const resultado = parametros.get('google');
    if (resultado === 'conectado') {
      setSucesso(`Conta Google conectada. ${parametros.get('eventos') ?? 0} banca(s) enviada(s) para a sua agenda.`);
    } else if (resultado === 'erro') {
      setErro(parametros.get('motivo') || 'Não foi possível conectar a conta Google.');
    }
    if (resultado) setParametros({}, { replace: true });
    carregar();
  }, []);

  async function conectar() {
    try {
      setProcessando(true);
      setErro('');
      const { url } = await googleApi.conectar();
      window.location.assign(url); // vai para a tela de consentimento do Google
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'Não foi possível iniciar a conexão.');
      setProcessando(false);
    }
  }

  async function executar(acao: () => Promise<{ mensagem: string }>) {
    try {
      setProcessando(true);
      setErro('');
      setSucesso((await acao()).mensagem);
      await carregar();
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'A operação falhou.');
    } finally {
      setProcessando(false);
    }
  }

  return (
    <Container className="mt-4 mb-5" style={{ maxWidth: '48rem' }}>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <h3>Integrações</h3>
        <Button variant="outline-secondary" onClick={() => navigate('/')}>Voltar</Button>
      </div>

      {erro && <Alert variant="danger" dismissible onClose={() => setErro('')}>{erro}</Alert>}
      {sucesso && <Alert variant="success" dismissible onClose={() => setSucesso('')}>{sucesso}</Alert>}

      <Card>
        <Card.Body>
          <div className="d-flex justify-content-between align-items-center mb-2">
            <Card.Title className="mb-0">Google Agenda</Card.Title>
            {status && (
              <Badge bg={status.conectado ? 'success' : 'secondary'}>
                {status.conectado ? 'Conectado' : 'Não conectado'}
              </Badge>
            )}
          </div>

          <Card.Text className="text-muted">
            Com a conta conectada, as bancas em que você participa entram automaticamente na sua
            agenda e são atualizadas quando forem reagendadas. O SIGOT só pede permissão para
            gerenciar eventos; não lê sua agenda nem guarda sua senha.
          </Card.Text>

          {!status ? (
            <Spinner animation="border" size="sm" />
          ) : !status.configurado ? (
            <Alert variant="info" className="mb-0">
              A integração ainda não foi configurada neste servidor. Os convites continuam chegando
              por e-mail com o arquivo .ics e o link "Adicionar ao Google Agenda".
            </Alert>
          ) : (
            <>
              {status.ultimo_erro && !status.conectado && (
                <Alert variant="warning">{status.ultimo_erro}</Alert>
              )}
              <div className="d-flex flex-wrap gap-2">
                {!status.conectado ? (
                  <Button onClick={conectar} disabled={processando}>Conectar conta Google</Button>
                ) : (
                  <>
                    <Button variant="outline-primary" disabled={processando} onClick={() => executar(googleApi.sincronizar)}>
                      Sincronizar agora
                    </Button>
                    <Button variant="outline-danger" disabled={processando} onClick={() => executar(googleApi.desconectar)}>
                      Desconectar
                    </Button>
                  </>
                )}
              </div>
              {status.conectado && status.dt_conexao && (
                <p className="small text-muted mt-2 mb-0">
                  Conectado em {new Date(status.dt_conexao).toLocaleString('pt-BR')}.
                </p>
              )}
            </>
          )}
        </Card.Body>
      </Card>
    </Container>
  );
}
