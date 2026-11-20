
import { Navigate, Route, Routes } from 'react-router-dom';

import RotaProtegida from '../auth/RotaProtegida';

import Cadastro from '../pages/Cadastro';
import Inicio from '../pages/Inicio';
import Login from '../pages/Login';
import AssiduidadePage from '../pages/atas/AssiduidadePage';
import BancasPage from '../pages/bancas/BancasPage';
import PlanilhaPage from '../pages/bancas/PlanilhaPage';
import VerificarDocumentoPage from '../pages/bancas/VerificarDocumentoPage';
import PerfilDocentePage from '../pages/docentes/PerfilDocentePage';
import DashboardPage from '../pages/dashboards/DashboardPage';
import InstrumentosPage from '../pages/instrumentos/InstrumentosPage';
import IntegracoesPage from '../pages/integracoes/IntegracoesPage';
import MatchPage from '../pages/match/MatchPage';
import ModeracaoMuralPage from '../pages/mural/ModeracaoMuralPage';
import MuralPage from '../pages/mural/MuralPage';
import PublicarMuralPage from '../pages/mural/PublicarMuralPage';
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
      {/* UC_009: públicas (link seguro do examinador e verificação de documento) */}
      <Route path="/planilha/:token" element={<PlanilhaPage />} />
      <Route path="/verificar/:codigo" element={<VerificarDocumentoPage />} />
      {/* UC_011: vitrine pública para as TVs do campus */}
      <Route path="/mural-tcc" element={<MuralPage />} />

      <Route element={<RotaProtegida />}>
        <Route path="/" element={<Inicio />} />
        {/* O backend limita o que cada perfil pode ver (UC_003 RNF02). */}
        <Route path="/tccs/:id" element={<TccDetalhePage />} />
        <Route path="/bancas" element={<BancasPage />} />
        <Route path="/match" element={<MatchPage />} />
        <Route path="/integracoes" element={<IntegracoesPage />} />
      </Route>

      <Route element={<RotaProtegida perfis={['ALUNO']} />}>
        <Route path="/meu-tcc" element={<MeuTccPage />} />
        <Route path="/mural/publicar" element={<PublicarMuralPage />} />
      </Route>

      <Route element={<RotaProtegida perfis={['PROFESSOR_DISCIPLINA']} />}>
        <Route path="/turmas" element={<TurmasPage />} />
        <Route path="/turmas/:id/alunos" element={<TurmaAlunosPage />} />
        <Route path="/turmas/:id/tccs" element={<TccsListaPage />} />
        <Route path="/turmas/:id/assiduidade" element={<AssiduidadePage />} />
        <Route path="/instrumentos" element={<InstrumentosPage />} />
        <Route path="/mural/moderacao" element={<ModeracaoMuralPage />} />
      </Route>

      <Route element={<RotaProtegida perfis={PERFIS_DOCENTES} />}>
        <Route path="/perfil-docente" element={<PerfilDocentePage />} />
        <Route path="/orientandos" element={<TccsListaPage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
