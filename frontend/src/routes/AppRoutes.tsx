import { Navigate, Route, Routes } from 'react-router-dom';
import RotaProtegida from '../auth/RotaProtegida';
import Cadastro from '../pages/Cadastro';
import Inicio from '../pages/Inicio';
import Login from '../pages/Login';

export default function AppRoutes() {
  return (
    <Routes>
      <Route path='/login' element={<Login />} />
      <Route path='/cadastro' element={<Cadastro />} />
      <Route element={<RotaProtegida />}>
        <Route path='/' element={<Inicio />} />
      </Route>
      <Route path='*' element={<Navigate to='/' replace />} />
    </Routes>
  );
}