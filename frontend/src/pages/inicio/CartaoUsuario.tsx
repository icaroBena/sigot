/*
 * Cartão do usuário (DESIGN_SYSTEM.md, seção 10.2): único bloco escuro do
 * portal. Mostra só dados que vêm de /auth/me/.
 */
import { Link } from 'react-router-dom';

import type { Usuario } from '../../types/auth';
import GrafismoUea from '../../components/ui/GrafismoUea';
import Icone from '../../components/ui/Icone';
import { PERFIS_DOCENTES, ROTULO_PERFIL, perfisOrdenados } from '../../components/layout/perfis';

interface Props {
  usuario: Usuario;
  onSair: () => void;
}

function iniciais(usuario: Usuario) {
  const partes = [usuario.first_name, usuario.last_name].filter(Boolean);
  if (partes.length === 0) return usuario.email.charAt(0).toUpperCase();
  return partes.map((p) => p.charAt(0).toUpperCase()).join('').slice(0, 2);
}

export default function CartaoUsuario({ usuario, onSair }: Props) {
  const nome = `${usuario.first_name} ${usuario.last_name}`.trim() || usuario.email;
  const perfis = perfisOrdenados(usuario.perfis);
  const ehDocente = usuario.perfis.some((p) => PERFIS_DOCENTES.includes(p));

  return (
    <section className="sg-cartao-usuario" aria-label="Seus dados">
      <GrafismoUea cor="var(--sg-verde-800)" className="sg-cartao-usuario__grafismo" />

      <div className="sg-cartao-usuario__avatar" aria-hidden="true">{iniciais(usuario)}</div>
      <h2 className="sg-cartao-usuario__nome">{nome}</h2>
      {perfis.length > 0 && (
        <p className="sg-cartao-usuario__perfis">
          {perfis.map((p) => ROTULO_PERFIL[p]).join(' · ')}
        </p>
      )}

      <dl className="sg-cartao-usuario__dados">
        {usuario.matricula && (
          <div>
            <dt>Matrícula</dt>
            <dd className="sg-numero">{usuario.matricula}</dd>
          </div>
        )}
        {usuario.curso_origem && (
          <div>
            <dt>Curso</dt>
            <dd>{usuario.curso_origem}</dd>
          </div>
        )}
        <div>
          <dt>Unidade</dt>
          <dd>Escola Superior de Tecnologia</dd>
        </div>
        <div>
          <dt>E-mail</dt>
          <dd className="text-break">{usuario.email}</dd>
        </div>
      </dl>

      <nav className="sg-cartao-usuario__links" aria-label="Sua conta">
        {ehDocente && (
          <Link to="/perfil-docente">
            <Icone nome="person-badge" /> Perfil acadêmico (Lattes)
          </Link>
        )}
        <Link to="/integracoes">
          <Icone nome="calendar-plus" /> Google Agenda
        </Link>
        <button type="button" onClick={onSair}>
          <Icone nome="box-arrow-right" /> Sair
        </button>
      </nav>
    </section>
  );
}
