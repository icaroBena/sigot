import { useState, type FormEvent } from 'react';
import { Alert, Button, Form, Spinner } from 'react-bootstrap';
import { Link, useNavigate } from 'react-router-dom';

import { useAuth } from '../auth/AuthContext';
import AssinaturaSigot from '../components/layout/AssinaturaSigot';
import AuthLayout from '../components/layout/AuthLayout';
import Icone from '../components/ui/Icone';

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [senha, setSenha] = useState('');
  const [mostrarSenha, setMostrarSenha] = useState(false);
  const [erro, setErro] = useState('');
  const [enviando, setEnviando] = useState(false);

  async function enviar(evento: FormEvent) {
    evento.preventDefault();
    setErro('');
    setEnviando(true);
    try {
      await login(email, senha);
      navigate('/');
    } catch {
      setErro('E-mail ou senha incorretos.');
    } finally {
      setEnviando(false);
    }
  }

  return (
    <AuthLayout>
      <div className="sg-auth__cabecalho">
        <AssinaturaSigot tamanhoLogo={56} grande />
        <h1 className="sg-auth__titulo">Acesse o SIGOT</h1>
        <p className="sg-auth__subtitulo">
          Sistema Integrado de Gestão de Orientação e Trabalhos de Conclusão de Curso
        </p>
        <div className="sg-filete" aria-hidden="true" />
      </div>

      {erro && <Alert variant="danger">{erro}</Alert>}

      <Form onSubmit={enviar}>
        <Form.Group className="mb-3" controlId="login-email">
          <Form.Label>E-mail</Form.Label>
          <div className="sg-campo-icone">
            <Icone nome="envelope" className="sg-campo-icone__icone" />
            <Form.Control
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
        </Form.Group>

        <Form.Group className="mb-4" controlId="login-senha">
          <Form.Label>Senha</Form.Label>
          <div className="sg-campo-icone sg-campo-icone--acao">
            <Icone nome="lock" className="sg-campo-icone__icone" />
            <Form.Control
              type={mostrarSenha ? 'text' : 'password'}
              autoComplete="current-password"
              value={senha}
              onChange={(e) => setSenha(e.target.value)}
              required
            />
            <button
              type="button"
              className="sg-campo-icone__acao"
              onClick={() => setMostrarSenha(!mostrarSenha)}
              aria-label={mostrarSenha ? 'Ocultar senha' : 'Mostrar senha'}
              aria-pressed={mostrarSenha}
              title={mostrarSenha ? 'Ocultar senha' : 'Mostrar senha'}
            >
              <Icone nome={mostrarSenha ? 'eye-slash' : 'eye'} tamanho={18} />
            </button>
          </div>
        </Form.Group>

        <Button type="submit" size="lg" className="w-100" disabled={enviando}>
          {enviando ? (
            <>
              <Spinner as="span" animation="border" size="sm" className="me-2" aria-hidden="true" />
              Entrando…
            </>
          ) : (
            'Entrar'
          )}
        </Button>
      </Form>

      <p className="sg-auth__alternativa">
        Ainda não tem conta? <Link to="/cadastro">Cadastre-se</Link>
      </p>
    </AuthLayout>
  );
}
