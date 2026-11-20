import { useEffect, useState } from 'react';
import { Alert, Badge, Button, Card, Container, Form, Modal, Spinner, Table } from 'react-bootstrap';
import { useNavigate } from 'react-router-dom';

import { useAuth } from '../../auth/AuthContext';
import { bancasApi } from '../../api/bancas';
import type { Banca, StatusBanca } from '../../types/banca';
import AgendarBancaModal from './AgendarBancaModal';
import FechamentoBancaModal from './FechamentoBancaModal';

// UC_008 + UC_009: "Gestão de Bancas Examinadoras" (professor) / "Minhas bancas" (demais).
const STATUS: Record<StatusBanca, { texto: string; cor: string }> = {
  AGENDADA: { texto: 'Agendada', cor: 'primary' },
  EM_ANDAMENTO: { texto: 'Em andamento', cor: 'info' },
  CONCLUIDA: { texto: 'Concluída', cor: 'success' },
  CANCELADA: { texto: 'Cancelada', cor: 'secondary' },
};

const COR_RESULTADO: Record<string, string> = {
  APROVADO: 'success',
  APROVADO_COM_RESSALVAS: 'warning',
  REPROVADO: 'danger',
};

function formatarData(iso: string) {
  const [a, m, d] = iso.split('-');
  return `${d}/${m}/${a}`;
}

export default function BancasPage() {
  const navigate = useNavigate();
  const { usuario, temPerfil } = useAuth();
  const ehProfessor = temPerfil('PROFESSOR_DISCIPLINA');

  const [bancas, setBancas] = useState<Banca[]>([]);
  const [filtro, setFiltro] = useState('AGENDADA,EM_ANDAMENTO');
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');
  const [sucesso, setSucesso] = useState('');
  const [aviso, setAviso] = useState('');

  const [mostrarModal, setMostrarModal] = useState(false);
  const [edicao, setEdicao] = useState<Banca | null>(null);
  const [fechamento, setFechamento] = useState<Banca | null>(null);
  const [encaminhar, setEncaminhar] = useState<Banca | null>(null);
  const [processando, setProcessando] = useState(false);

  async function carregar(status = filtro) {
    try {
      setCarregando(true);
      setErro('');
      setBancas(await bancasApi.listar(status || undefined));
    } catch (error: any) {
      setErro(error.response?.data?.detail || 'Não foi possível carregar as bancas.');
    } finally {
      setCarregando(false);
    }
  }

  useEffect(() => {
    carregar();
  }, []);

  async function abrirPlanilha(banca: Banca) {
    try {
      const { token } = await bancasApi.minhaPlanilha(banca.id);
      navigate(`/planilha/${token}`);
    } catch (e: any) {
      setErro(e.response?.data?.detail || 'Não foi possível abrir a planilha.');
    }
  }

  async function baixar(acao: () => Promise<void>) {
    try {
      await acao();
    } catch {
      setErro('Não foi possível baixar o documento.');
    }
  }

  async function confirmarEncaminhamento() {
    if (!encaminhar) return;
    try {
      setProcessando(true);
      const resposta = await bancasApi.encaminharTcc2(encaminhar.id);
      setSucesso(resposta.mensagem);
      setAviso(resposta.aviso);
      setEncaminhar(null);
      carregar();
    } catch (e: any) {
      setErro(e.response?.data?.detail || 'Não foi possível encaminhar para o TCC2.');
      setEncaminhar(null);
    } finally {
      setProcessando(false);
    }
  }

  return (
    <Container className="mt-4 mb-5">
      <div className="d-flex flex-wrap gap-2 justify-content-between align-items-center mb-4">
        <div>
          <h3>{ehProfessor ? 'Gestão de Bancas Examinadoras' : 'Minhas Bancas'}</h3>
          <p className="text-muted mb-0">Sessões públicas de defesa de TCC.</p>
        </div>
        <div className="d-flex gap-2">
          <Button variant="outline-secondary" onClick={() => navigate('/')}>Voltar</Button>
          {ehProfessor && (
            <Button variant="success" onClick={() => { setEdicao(null); setMostrarModal(true); }}>
              Agendar Nova Banca
            </Button>
          )}
        </div>
      </div>

      {erro && <Alert variant="danger" dismissible onClose={() => setErro('')}>{erro}</Alert>}
      {sucesso && <Alert variant="success" dismissible onClose={() => setSucesso('')}>{sucesso}</Alert>}
      {aviso && <Alert variant="warning" dismissible onClose={() => setAviso('')}>{aviso}</Alert>}

      <Form.Select className="mb-3" style={{ maxWidth: '16rem' }} value={filtro}
        onChange={(e) => { setFiltro(e.target.value); carregar(e.target.value); }}>
        <option value="AGENDADA,EM_ANDAMENTO">Agendadas / em andamento</option>
        <option value="CONCLUIDA">Concluídas</option>
        <option value="">Todas</option>
      </Form.Select>

      <Card>
        <Card.Body>
          {carregando ? (
            <div className="text-center my-4"><Spinner animation="border" /></div>
          ) : bancas.length === 0 ? (
            <Alert variant="info" className="mb-0">Nenhuma banca encontrada.</Alert>
          ) : (
            <Table responsive hover className="align-middle mb-0">
              <thead>
                <tr>
                  <th>Data</th>
                  <th>Aluno / Trabalho</th>
                  <th>Nível</th>
                  <th>Banca</th>
                  <th>Local</th>
                  <th>Status</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {bancas.map((b) => {
                  const meuMembro = b.membros.find((m) => m.id_docente_interno === usuario?.id);
                  const souPresidente = meuMembro?.tp_papel_banca === 'ORIENTADOR';
                  const souProfessorDaTurma = b.id_professor_turma === usuario?.id;
                  const aberta = b.status_banca === 'AGENDADA' || b.status_banca === 'EM_ANDAMENTO';
                  const concluida = b.status_banca === 'CONCLUIDA';

                  return (
                    <tr key={b.id}>
                      <td className="text-nowrap">
                        {formatarData(b.dt_defesa)}
                        <div className="small text-muted">{b.hr_inicio.slice(0, 5)}–{b.hr_fim.slice(0, 5)}</div>
                      </td>
                      <td>
                        {b.nome_aluno}
                        <div className="small text-muted">{b.titulo_tcc}</div>
                      </td>
                      <td><Badge bg="secondary">{b.nivel_tcc}</Badge></td>
                      <td className="small">
                        {b.membros.map((m) => (
                          <div key={m.id}>
                            {m.nome} <span className="text-muted">({m.papel})</span>
                            {aberta && m.ind_submetido && <Badge bg="success" className="ms-1">✓</Badge>}
                          </div>
                        ))}
                      </td>
                      <td className="small text-break">{b.txt_local_link}</td>
                      <td>
                        <Badge bg={STATUS[b.status_banca].cor}>{STATUS[b.status_banca].texto}</Badge>
                        {concluida && b.ind_resultado && (
                          <div className="mt-1">
                            <Badge bg={COR_RESULTADO[b.ind_resultado]} text={b.ind_resultado === 'APROVADO_COM_RESSALVAS' ? 'dark' : undefined}>
                              {b.resultado} · {b.vl_media_final}
                            </Badge>
                          </div>
                        )}
                        {b.transicao_tcc2 && (
                          <div className="small text-muted mt-1">TCC2 {b.transicao_tcc2.ano_periodo_destino}: {b.transicao_tcc2.status}</div>
                        )}
                      </td>
                      <td>
                        <div className="d-flex flex-column gap-1">
                          {meuMembro && aberta && !meuMembro.ind_submetido && (
                            <Button size="sm" onClick={() => abrirPlanilha(b)}>Avaliar</Button>
                          )}
                          {souPresidente && aberta && (
                            <Button size="sm" variant="outline-success" onClick={() => setFechamento(b)}>Fechamento</Button>
                          )}
                          {ehProfessor && souProfessorDaTurma && b.status_banca === 'AGENDADA' && (
                            <Button size="sm" variant="outline-primary" onClick={() => { setEdicao(b); setMostrarModal(true); }}>
                              Reagendar / Editar
                            </Button>
                          )}
                          {concluida && b.cod_verificacao_ata && (
                            <Button size="sm" variant="outline-secondary" onClick={() => baixar(() => bancasApi.baixarAta(b.id))}>
                              Baixar Ata (PDF)
                            </Button>
                          )}
                          {concluida && meuMembro && (
                            <Button size="sm" variant="outline-secondary" onClick={() => baixar(() => bancasApi.baixarDeclaracao(b.id))}>
                              Minha declaração
                            </Button>
                          )}
                          {concluida && souProfessorDaTurma && b.motivo_inelegivel_tcc2 === null && (
                            <Button size="sm" variant="warning" onClick={() => setEncaminhar(b)}>
                              Encaminhar para TCC2
                            </Button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </Table>
          )}
        </Card.Body>
      </Card>

      <AgendarBancaModal
        show={mostrarModal}
        banca={edicao}
        onHide={() => setMostrarModal(false)}
        onSalvo={(resposta) => {
          setMostrarModal(false);
          setSucesso(resposta.mensagem);
          carregar();
        }}
      />

      <FechamentoBancaModal
        banca={fechamento}
        onHide={() => setFechamento(null)}
        onConsolidada={(mensagem) => {
          setFechamento(null);
          setSucesso(mensagem);
          setFiltro('CONCLUIDA');
          carregar('CONCLUIDA');
        }}
      />

      {/* UC_009 FA01: modal explicativo do avanço direto (RN03). */}
      <Modal show={encaminhar !== null} onHide={() => !processando && setEncaminhar(null)} centered>
        <Modal.Header closeButton={!processando}>
          <Modal.Title>Encaminhar para TCC2 (Aproveitar Artigo Publicado)</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <p>
            <strong>{encaminhar?.nome_aluno}</strong> foi aprovado(a) em TCC1 com Artigo Publicado
            (média {encaminhar?.vl_media_final}).
          </p>
          <p className="mb-0">
            A nota será replicada e o aluno será matriculado na turma de TCC2 do período seguinte,
            com o mesmo trabalho e orientador. Se a turma ainda não existir, ele fica pré-alocado.
          </p>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setEncaminhar(null)} disabled={processando}>Cancelar</Button>
          <Button variant="warning" onClick={confirmarEncaminhamento} disabled={processando}>
            {processando ? 'Encaminhando...' : 'Confirmar encaminhamento'}
          </Button>
        </Modal.Footer>
      </Modal>
    </Container>
  );
}
