import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from './AuthContext';

interface Props {
  perfis?: string[];
}

export default function RotaProtegida({ perfis }: Props) {
  const { usuario, carregando } = useAuth();

  if (carregando) return <p className='text-center mt-5'>Carregando...</p>;
  if (!usuario) return <Navigate to='/login' replace />;
  if (perfis && !perfis.some((p) => usuario.perfis.includes(p))) {
    return <p className='text-center mt-5'>Você não tem permissão para acessar esta página.</p>;
  }
  return <Outlet />;
}