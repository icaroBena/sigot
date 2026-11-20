import { useEffect, useState } from 'react';
import { Alert, Button, Container, Spinner } from 'react-bootstrap';
import { useNavigate, useParams } from 'react-router-dom';

import { useAuth } from '../../auth/AuthContext';
import { tccsApi } from '../../api/tccs';
import type { Tcc } from '../../types/tcc';
import AtasTcc from '../atas/AtasTcc';
import CancelarTccModal from './CancelarTccModal';
import SubstituirOrientadorModal from './SubstituirOrientadorModal';
import TccFicha from './TccFicha';

// UC_003 Fluxo Principal (consulta por orientador/professor) + UC_004 FA02.
export default function TccDetalhePage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { usuario } = useAuth();

  const [tcc, setTcc] = useState<Tcc | null>(null);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [alerta, setAlerta] = useState('');
  const [mostrarSubstituir, setMostrarSubstituir] = useState(false);
  const [mostrarCancelar, setMostrarCancelar] = useState(false);

  async function carregar() {
    try {
      setCarregando(true);
      setErro('');
      setTcc(await tccsApi.obter(Number(id)));
    } catch (error: any) {
      setTcc(null);
      setErro(
        error.response?.status === 404
          ? 'TCC não encontrado ou você não tem acesso a ele.'
          : error.response?.data?.detail || 'Não foi possível carregar o TCC.',
      );
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    carregar();
  }, [id]);

  const ehProfessorDaTurma = !!tcc && usuario?.id === tcc.id_professor_turma;

  return (
    <Container className="mt-4 mb-5">
      <div className="d-flex justify-content-between align-items-center mb-4">
        <h3>Trabalho de Conclusão de Curso</h3>
        <Button variant="outline-secondary" onClick={() => navigate(-1)}>
          Voltar
        </Button>
      </div>

      {erro && <Alert variant="danger">{erro}</Alert>}
      {sucesso && <Alert variant="success" dismissible onClose={() => setSucesso('')}>{sucesso}</Alert>}
      {alerta && <Alert variant="warning" dismissible onClose={() => setAlerta('')}>{alerta}</Alert>}

      {carregando ? (
        <div className="text-center my-5"><Spinner animation="border" /></div>
      ) : tcc && (
        <>
          <TccFicha tcc={tcc} />

          {ehProfessorDaTurma && (
            <div className="d-flex flex-wrap gap-2 mt-3">
              <Button onClick={() => setMostrarSubstituir(true)}>Substituir Orientador</Button>
              <Button variant="outline-danger" onClick={() => setMostrarCancelar(true)}>
                Cancelar Registro de Proposta
              </Button>
            </div>
          )}

          {/* UC_006: só o orientador titular valida/devolve (FA01). */}
          <AtasTcc
            idTcc={tcc.id}
            podeRegistrar={usuario?.id === tcc.id_aluno}
            ehOrientador={usuario?.id === tcc.orientador?.id}
            temOrientador={!!tcc.orientador}
            onAlterado={carregar}
          />
        </>
      )}

      <SubstituirOrientadorModal
        tcc={mostrarSubstituir ? tcc : null}
        onHide={() => setMostrarSubstituir(false)}
        onSubstituido={(resposta) => {
          setMostrarSubstituir(false);
          setSucesso(resposta.mensagem);
          setAlerta(resposta.alerta_sobrecarga ?? '');
          carregar();
        }}
      />

      <CancelarTccModal
        tcc={mostrarCancelar ? tcc : null}
        onHide={() => setMostrarCancelar(false)}
        onCancelado={() => {
          setMostrarCancelar(false);
          navigate(-1);
        }}
      />
    </Container>
  );
}
