/*
 * Página inicial (DESIGN_SYSTEM.md, seção 10).
 * Desktop: cartão do usuário | saudação, atalhos e conteúdo | agenda.
 */
import { useEffect, useState } from 'react';
import { Alert, Button, Placeholder } from 'react-bootstrap';
import { Link, useNavigate } from 'react-router-dom';

import { useAuth } from '../auth/AuthContext';
import { matriculasApi } from '../api/matriculas';
import Icone from '../components/ui/Icone';
import AutoInscricaoModal from './matriculas/AutoInscricaoModal';
import AlertasSobrecarga from './dashboards/AlertasSobrecarga';
import CartaoUsuario from './inicio/CartaoUsuario';
import PainelAgenda from './inicio/PainelAgenda';
import { atalhosDoUsuario } from './inicio/atalhos';
import type { MinhaMatricula } from '../types/matricula';
import { MSG } from '../messages';

function dataDeHoje() {
  const texto = new Date().toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'long' });
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}

export default function Inicio() {
  const { usuario, logout, temPerfil } = useAuth();
  const navigate = useNavigate();

  const ehAluno = temPerfil('ALUNO');
  const ehDocente =
    temPerfil('PROFESSOR_DISCIPLINA') || temPerfil('ORIENTADOR') || temPerfil('COORDENADOR_CURSO');

  const [matriculas, setMatriculas] = useState<MinhaMatricula[]>([]);
  const [carregando, setCarregando] = useState(ehAluno);
  const [erro, setErro] = useState('');
  const [mostrarModal, setMostrarModal] = useState(false);

  function sair() {
    logout();
    navigate('/login');
  }

  async function carregarMatriculas() {
    try {
      setErro('');

      const resposta = await matriculasApi.minhas();

      setMatriculas(resposta.results);
    } catch {
      setErro('Não foi possível carregar suas turmas.');
    } finally {
      setCarregando(false);
    }
  }

  // /matriculas/minhas/ só existe para ALUNO; os outros perfis não chamam.
  useEffect(() => {
    if (ehAluno) carregarMatriculas();
  }, [ehAluno]);

  async function atualizarMatriculas() {
    await carregarMatriculas();
    setMostrarModal(false);
  }

  if (!usuario) return null;

  const atalhos = atalhosDoUsuario(usuario.perfis);
  const semPerfil = !ehAluno && !ehDocente;

  return (
    <div className="sg-pagina">
      <div className="sg-inicio">
        <aside className="sg-inicio__perfil">
          <CartaoUsuario usuario={usuario} onSair={sair} />
        </aside>

        <main className="sg-inicio__principal" id="conteudo">
          <header className="sg-inicio__saudacao">
            <h1 className="sg-titulo-pagina">
              {usuario.first_name ? `Olá, ${usuario.first_name}` : 'Olá'}
            </h1>
            <p className="sg-descricao">{dataDeHoje()}</p>
          </header>

          {ehDocente && <AlertasSobrecarga />}

          {semPerfil ? (
            <div className="sg-painel sg-estado-vazio">
              <h2 className="h5">Seu perfil ainda não foi definido</h2>
              <p className="mb-0">
                As funcionalidades do seu perfil ainda estão em desenvolvimento.
              </p>
            </div>
          ) : (
            <section aria-labelledby="atalhos-titulo">
              <h2 id="atalhos-titulo" className="sg-rotulo-secao">Acesso rápido</h2>
              <ul className="sg-atalhos">
                {atalhos.map((a) => (
                  <li key={a.chave}>
                    <Link
                      to={a.para}
                      className="sg-atalho"
                      {...(a.novaAba ? { target: '_blank', rel: 'noopener noreferrer' } : {})}
                    >
                      <span className="sg-atalho__icone">
                        <Icone nome={a.icone} tamanho={20} />
                      </span>
                      <span className="sg-atalho__rotulo">
                        {a.rotulo}
                        {a.novaAba && (
                          <>
                            {' '}
                            <Icone nome="box-arrow-up-right" tamanho={12} />
                            <span className="visually-hidden">(abre em nova aba)</span>
                          </>
                        )}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {ehAluno && (
            <section className="sg-painel" aria-labelledby="turmas-titulo">
              <div className="sg-painel__cabecalho">
                <h2 id="turmas-titulo" className="sg-painel__titulo">Minhas turmas</h2>
                {matriculas.length > 0 && (
                  <Button variant="outline-secondary" size="sm" onClick={() => setMostrarModal(true)}>
                    <Icone nome="plus-lg" className="me-1" />
                    Entrar em outra turma
                  </Button>
                )}
              </div>

              {erro && (
                <Alert variant="danger" className="mb-0">
                  {erro}
                </Alert>
              )}

              {carregando ? (
                <div aria-busy="true">
                  <Placeholder as="div" animation="glow" className="py-2">
                    <Placeholder xs={4} /> <Placeholder xs={6} />
                  </Placeholder>
                  <Placeholder as="div" animation="glow" className="py-2">
                    <Placeholder xs={3} /> <Placeholder xs={5} />
                  </Placeholder>
                </div>
              ) : !erro && matriculas.length === 0 ? (
                <div className="sg-estado-vazio">
                  <Icone nome="people" tamanho={40} className="sg-estado-vazio__icone" />
                  <p>{MSG.matricula.nenhumaMatricula}</p>
                  <Button onClick={() => setMostrarModal(true)}>Entrar em uma turma</Button>
                </div>
              ) : (
                <ul className="sg-lista">
                  {matriculas.map((m) => (
                    <li key={m.id} className="sg-lista__item">
                      <span className="sg-lista__titulo">{m.cod_turma}</span>
                      <span className="sg-lista__meta">
                        {m.ano_letivo}/{m.periodo_letivo} · {m.ind_nivel_tcc} · {m.sigla_curso_turma}
                      </span>
                    </li>
                  ))}
                </ul>
              )}

              <AutoInscricaoModal
                show={mostrarModal}
                onHide={() => setMostrarModal(false)}
                onSucesso={atualizarMatriculas}
              />
            </section>
          )}
        </main>

        {!semPerfil && (
          <aside className="sg-inicio__lateral">
            <PainelAgenda />
          </aside>
        )}
      </div>
    </div>
  );
}
