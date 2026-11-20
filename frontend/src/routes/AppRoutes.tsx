
import { Navigate, Route, Routes } from 'react-router-dom';

import RotaProtegida from '../auth/RotaProtegida';

import Cadastro from '../pages/Cadastro';
import Inicio from '../pages/Inicio';
import Login from '../pages/Login';
import PerfilDocentePage from '../pages/docentes/PerfilDocentePage';
import TurmaAlunosPage from '../pages/matriculas/TurmaAlunosPage';
import MeuTccPage from '../pages/tccs/MeuTccPage';
import TccDetalhePage from '../pages/tccs/TccDetalhePage';
import TccsListaPage from '../pages/tccs/TccsListaPage';
import TurmasPage from '../pages/turmas/TurmasPage';

const PERFIS_DOCENTES = ['ORIENTADOR', 'PROFESSOR_DISCIPLINA', 'COORDENADOR_CURSO'];

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/cadastro" element={<Cadastro />} />

      <Route element={<RotaProtegida />}>
        <Route path="/" element={<Inicio />} />
        {/* O backend limita o que cada perfil pode ver (UC_003 RNF02). */}
        <Route path="/tccs/:id" element={<TccDetalhePage />} />
      </Route>

      <Route element={<RotaProtegida perfis={['ALUNO']} />}>
        <Route path="/meu-tcc" element={<MeuTccPage />} />
      </Route>

      <Route element={<RotaProtegida perfis={['PROFESSOR_DISCIPLINA']} />}>
        <Route path="/turmas" element={<TurmasPage />} />
        <Route path="/turmas/:id/alunos" element={<TurmaAlunosPage />} />
        <Route path="/turmas/:id/tccs" element={<TccsListaPage />} />
      </Route>

      <Route element={<RotaProtegida perfis={PERFIS_DOCENTES} />}>
        <Route path="/perfil-docente" element={<PerfilDocentePage />} />
        <Route path="/orientandos" element={<TccsListaPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
