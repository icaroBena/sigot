import { useState, type FormEvent } from 'react';
import { Alert, Button, Card, Container, Form } from 'react-bootstrap';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [senha, setSenha] = useState('');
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
    <Container style={{ maxWidth: 420 }} className='mt-5'>
      <Card body>
        <h3 className='mb-3'>Entrar no SIGOT</h3>
        {erro && <Alert variant='danger'>{erro}</Alert>}
        <Form onSubmit={enviar}>
          <Form.Group className='mb-3'>
            <Form.Label>Nome de usuário</Form.Label>
            <Form.Control type='email' value={email} onChange={(e) => setEmail(e.target.value)} required />
          </Form.Group>
          <Form.Group className='mb-3'>
            <Form.Label>Senha</Form.Label>
            <Form.Control type='password' value={senha} onChange={(e) => setSenha(e.target.value)} required />
          </Form.Group>
          <Button type='submit' className='w-100' disabled={enviando}>
            {enviando ? 'Entrando...' : 'Entrar'}
          </Button>
        </Form>
        <p className='mt-3 mb-0 text-center'>
          Ainda não tem conta? <Link to='/cadastro'>Cadastre-se</Link>
        </p>
      </Card>
    </Container>
  );
}