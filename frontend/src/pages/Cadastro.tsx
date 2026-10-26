import { useEffect, useState, type FormEvent } from 'react';
import { Alert, Button, Card, Col, Container, Form, Row } from 'react-bootstrap';
import { Link, useNavigate } from 'react-router-dom';
import { isAxiosError } from 'axios';
import { api } from '../api/client';
import type { Curso } from '../types/auth';

function mensagensDeErro(dados: unknown): string[] {
  if (typeof dados !== 'object' || dados === null) {
    return ['Não foi possível concluir o cadastro.'];
  }
  return Object.values(dados as Record<string, string[] | string>).flat();
}

export default function Cadastro() {
  const navigate = useNavigate();
  const [cursos, setCursos] = useState<Curso[]>([]);
  const [erros, setErros] = useState<string[]>([]);
  const [enviando, setEnviando] = useState(false);
  const [form, setForm] = useState({
    nome: '',
    sobrenome: '',
    email: '',
    matricula: '',
    id_curso_origem: '',
    senha: '',
    confirmar_senha: '',
  });

  useEffect(() => {
    api.get<Curso[]>('/cursos/').then((resposta) => setCursos(resposta.data));
  }, []);

  function alterar(campo: string, valor: string) {
    setForm((anterior) => ({ ...anterior, [campo]: valor }));
  }

  async function enviar(evento: FormEvent) {
    evento.preventDefault();
    setErros([]);
    setEnviando(true);
    try {
      await api.post('/auth/cadastro/', form);
      navigate('/login');
    } catch (erro) {
      if (isAxiosError(erro)) setErros(mensagensDeErro(erro.response?.data));
      else setErros(['Erro inesperado. Tente novamente.']);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Container style={{ maxWidth: 560 }} className='my-5'>
      <Card body>
        <h3 className='mb-3'>Cadastro de Aluno</h3>
        {erros.length > 0 && (
          <Alert variant='danger'>
            {erros.map((mensagem) => (
              <div key={mensagem}>{mensagem}</div>
            ))}
          </Alert>
        )}
        <Form onSubmit={enviar}>
          <Row className='mb-3'>
            <Col>
              <Form.Label>Nome</Form.Label>
              <Form.Control value={form.nome} onChange={(e) => alterar('nome', e.target.value)} required />
            </Col>
            <Col>
              <Form.Label>Sobrenome</Form.Label>
              <Form.Control value={form.sobrenome} onChange={(e) => alterar('sobrenome', e.target.value)} required />
            </Col>
          </Row>
          <Form.Group className='mb-3'>
            <Form.Label>E-mail</Form.Label>
            <Form.Control type='email' value={form.email} onChange={(e) => alterar('email', e.target.value)} required />
          </Form.Group>
          <Row className='mb-3'>
            <Col>
              <Form.Label>Matrícula</Form.Label>
              <Form.Control value={form.matricula} onChange={(e) => alterar('matricula', e.target.value)} required />
            </Col>
            <Col>
              <Form.Label>Curso de origem</Form.Label>
              <Form.Select value={form.id_curso_origem} onChange={(e) => alterar('id_curso_origem', e.target.value)} required>
                <option value=''>Selecione...</option>
                {cursos.map((curso) => (
                  <option key={curso.id} value={curso.id}>
                    {curso.sigla} - {curso.nome}
                  </option>
                ))}
              </Form.Select>
            </Col>
          </Row>
          <Form.Group className='mb-3'>
            <Form.Label>Senha</Form.Label>
            <Form.Control type='password' value={form.senha} onChange={(e) => alterar('senha', e.target.value)} required />
          </Form.Group>
          <Form.Group className='mb-3'>
            <Form.Label>Confirmar senha</Form.Label>
            <Form.Control type='password' value={form.confirmar_senha} onChange={(e) => alterar('confirmar_senha', e.target.value)} required />
          </Form.Group>
          <Button type='submit' className='w-100' disabled={enviando}>
            {enviando ? 'Cadastrando...' : 'Criar conta'}
          </Button>
        </Form>
        <p className='mt-3 mb-0 text-center'>
          Já tem conta? <Link to='/login'>Entrar</Link>
        </p>
      </Card>
    </Container>
  );
}