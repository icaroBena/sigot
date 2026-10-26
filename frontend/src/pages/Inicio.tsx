import { Button, Container } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';

export default function Inicio() {
  const { usuario, logout } = useAuth();
  const navigate = useNavigate();

  function sair() {
    logout();
    navigate('/login');
  }

  return (
    <Container className='mt-5'>
      <h3>Olá, {usuario?.first_name}!</h3>
      <p>Seus perfis: {usuario?.perfis.join(', ') || 'nenhum'}</p>
      <Button variant='outline-secondary' onClick={sair}>
        Sair
      </Button>
    </Container>
  );
}