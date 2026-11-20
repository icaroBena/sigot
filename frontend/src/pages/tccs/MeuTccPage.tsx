import { useEffect, useState } from 'react';
import { Alert, Button, Card, Container, Spinner } from 'react-bootstrap';
import { useNavigate, useSearchParams } from 'react-router-dom';

import { tccsApi } from '../../api/tccs';
import type { MeuTcc, RespostaTcc } from '../../types/tcc';
import AtasTcc from '../atas/AtasTcc';
import CancelarTccModal from './CancelarTccModal';
import TccFicha from './TccFicha';
import TccFormModal from './TccFormModal';

// UC_003 - aba "Meu TCC" do aluno.
export default function MeuTccPage() {
  const navigate = useNavigate();
  // UC_005 A1.4: orientador pré-selecionado no painel de Match (?orientador=ID).
  const [parametros] = useSearchParams();
  const orientadorInicial = Number(parametros.get('orientador')) || null;

  const [dados, setDados] = useState<MeuTcc | null>(null);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [alerta, setAlerta] = useState('');

  const [mostrarForm, setMostrarForm] = useState(false);
  const [mostrarCancelar, setMostrarCancelar] = useState(false);

  async function carregar() {
    try {
      setCarregando(true);
      setErro('');
      setDados(await tccsApi.meu());
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar o seu TCC.');
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    carregar();
  }, []);

  // Veio do Match e ainda não tem TCC: abre o cadastro com o orientador escolhido.
  useEffect(() => {
    if (orientadorInicial && dados?.matricula && !dados.tcc) setMostrarForm(true);
  }, [orientadorInicial, dados]);

  function aoSalvar(resposta: RespostaTcc) {
    setMostrarForm(false);
    setSucesso(resposta.mensagem);
    // UC_004 FA01: alerta amarelo de sobrecarga, sem bloquear.
    setAlerta(resposta.alerta_sobrecarga ?? '');
    setDados((atual) => (atual ? { ...atual, tcc: resposta.tcc } : atual));
  }

  const tcc = dados?.tcc ?? null;
  const matricula = dados?.matricula ?? null;

  return (
    <Container className="mt-4 mb-5">
      <div className="d-flex flex-wrap gap-2 justify-content-between align-items-center mb-4">
        <div>
          <h3>Meu TCC</h3>
          <p className="text-muted mb-0">Dados conceituais e estruturais do seu trabalho.</p>
        </div>
        <Button variant="outline-secondary" onClick={() => navigate('/')}>
          Voltar
        </Button>
      </div>

      {erro && <Alert variant="danger" dismissible onClose={() => setErro('')}>{erro}</Alert>}
      {sucesso && <Alert variant="success" dismissible onClose={() => setSucesso('')}>{sucesso}</Alert>}
      {alerta && <Alert variant="warning" dismissible onClose={() => setAlerta('')}>{alerta}</Alert>}

      {carregando ? (
        <div className="text-center my-5"><Spinner animation="border" /></div>
      ) : !matricula ? (
        <Alert variant="info">
          Você precisa estar matriculado em uma turma ativa de TCC para cadastrar a proposta.
          Use "Entrar em uma turma" na página inicial.
        </Alert>
      ) : !tcc ? (
        <Card>
          <Card.Body>
            <Card.Title>Turma {matricula.cod_turma} · {matricula.nivel_tcc}</Card.Title>
            <Card.Text>Você ainda não cadastrou os dados do seu TCC.</Card.Text>
            <Button onClick={() => setMostrarForm(true)}>Cadastrar Dados do TCC</Button>
          </Card.Body>
        </Card>
      ) : (
        <>
          <TccFicha tcc={tcc} />
          <div className="d-flex flex-wrap gap-2 mt-3">
            <Button onClick={() => setMostrarForm(true)}>Atualizar Dados do TCC</Button>
            <Button variant="outline-danger" onClick={() => setMostrarCancelar(true)}>
              Cancelar Registro de Proposta
            </Button>
          </div>

          {/* UC_006: "Minhas Orientações / Atas de Reunião" */}
          <AtasTcc
            idTcc={tcc.id}
            podeRegistrar
            ehOrientador={false}
            temOrientador={!!tcc.orientador}
          />
        </>
      )}

      {matricula && (
        <TccFormModal
          show={mostrarForm}
          tcc={tcc}
          matricula={matricula}
          orientadorInicial={orientadorInicial}
          onHide={() => setMostrarForm(false)}
          onSalvo={aoSalvar}
        />
      )}

      <CancelarTccModal
        tcc={mostrarCancelar ? tcc : null}
        onHide={() => setMostrarCancelar(false)}
        onCancelado={(mensagem) => {
          setMostrarCancelar(false);
          setSucesso(mensagem);
          setAlerta('');
          carregar();
        }}
      />
    </Container>
  );
}
