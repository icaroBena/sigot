
import { Navigate, Route, Routes } from 'react-router-dom';

import RotaProtegida from '../auth/RotaProtegida';

import Cadastro from '../pages/Cadastro';
import Inicio from '../pages/Inicio';
import Login from '../pages/Login';
import TurmaAlunosPage from '../pages/matriculas/TurmaAlunosPage';
import TurmasPage from '../pages/turmas/TurmasPage';

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/cadastro" element={<Cadastro />} />

      <Route element={<RotaProtegida />}>
        <Route path="/" element={<Inicio />} />
      </Route>

      <Route element={<RotaProtegida perfis={['PROFESSOR_DISCIPLINA']} />}>
        <Route path="/turmas" element={<TurmasPage />} />
        <Route
          path="/turmas/:id/alunos"
          element={<TurmaAlunosPage />}
        />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
