/*
 * Painel "Agenda" do Início (DESIGN_SYSTEM.md, seção 10.2.1).
 * Só eventos reais: bancas agendadas/em andamento e o prazo de notas
 * (dt_limite_notas) que vem junto com cada banca. Lista só os dias com evento.
 */
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

import { bancasApi } from '../../api/bancas';
import Icone from '../../components/ui/Icone';
import type { Banca } from '../../types/banca';

interface Evento {
  chave: string;
  data: Date;
  hora: string | null;
  titulo: string;
  detalhe: string;
}

const DIAS_CURTOS = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];

// 'AAAA-MM-DD' -> data local (new Date('AAAA-MM-DD') seria UTC e podia voltar um dia).
function dataLocal(iso: string) {
  const [ano, mes, dia] = iso.slice(0, 10).split('-').map(Number);
  return new Date(ano, mes - 1, dia);
}

function mesmoDia(a: Date, b: Date) {
  return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
}

function formatarDia(data: Date) {
  return data.toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit' });
}

function montarEventos(bancas: Banca[], hoje: Date): Evento[] {
  const eventos: Evento[] = [];
  const prazosVistos = new Set<string>();

  for (const b of bancas) {
    if (b.status_banca !== 'AGENDADA' && b.status_banca !== 'EM_ANDAMENTO') continue;

    const dataDefesa = dataLocal(b.dt_defesa);
    if (dataDefesa >= hoje) {
      eventos.push({
        chave: `banca-${b.id}`,
        data: dataDefesa,
        hora: b.hr_inicio?.slice(0, 5) ?? null,
        titulo: `Banca de ${b.nome_aluno}`,
        detalhe: b.txt_local_link,
      });
    }

    const chavePrazo = `${b.id_turma}-${b.dt_limite_notas}`;
    if (b.dt_limite_notas && !prazosVistos.has(chavePrazo)) {
      const dataPrazo = dataLocal(b.dt_limite_notas);
      if (dataPrazo >= hoje) {
        prazosVistos.add(chavePrazo);
        eventos.push({
          chave: `prazo-${chavePrazo}`,
          data: dataPrazo,
          hora: null,
          titulo: 'Prazo para lançar notas',
          detalhe: `Turma ${b.cod_turma}`,
        });
      }
    }
  }

  return eventos.sort((a, b) => a.data.getTime() - b.data.getTime() || (a.hora ?? '').localeCompare(b.hora ?? ''));
}

export default function PainelAgenda() {
  const [eventos, setEventos] = useState<Evento[] | null>(null);
  const [falhou, setFalhou] = useState(false);

  const hoje = new Date();
  hoje.setHours(0, 0, 0, 0);

  useEffect(() => {
    const inicioDoDia = new Date();
    inicioDoDia.setHours(0, 0, 0, 0);
    bancasApi
      .listar()
      .then((bancas) => setEventos(montarEventos(bancas, inicioDoDia)))
      .catch(() => setFalhou(true)); // a agenda é complementar: falha não atrapalha o Início
  }, []);

  // Semana atual (domingo a sábado), como na agenda do portal da UEA.
  const domingo = new Date(hoje);
  domingo.setDate(hoje.getDate() - hoje.getDay());
  const semana = Array.from({ length: 7 }, (_, i) => {
    const dia = new Date(domingo);
    dia.setDate(domingo.getDate() + i);
    return dia;
  });

  const proximos = (eventos ?? []).slice(0, 5);

  return (
    <section className="sg-painel sg-agenda" aria-labelledby="agenda-titulo">
      <h2 id="agenda-titulo" className="sg-rotulo-secao">Agenda</h2>

      <ol className="sg-agenda__semana" aria-label="Semana atual">
        {semana.map((dia) => {
          const ehHoje = mesmoDia(dia, hoje);
          const temEvento = (eventos ?? []).some((e) => mesmoDia(e.data, dia));
          return (
            <li key={dia.toISOString()} className={ehHoje ? 'sg-agenda__dia sg-agenda__dia--hoje' : 'sg-agenda__dia'}>
              <span className="sg-agenda__dia-nome">{DIAS_CURTOS[dia.getDay()]}</span>
              <span className="sg-agenda__dia-numero" aria-current={ehHoje ? 'date' : undefined}>
                {dia.getDate()}
              </span>
              <span className={temEvento ? 'sg-agenda__marca sg-agenda__marca--ativa' : 'sg-agenda__marca'}>
                {temEvento && <span className="visually-hidden">tem compromisso</span>}
              </span>
            </li>
          );
        })}
      </ol>

      {eventos === null && !falhou && <p className="sg-agenda__vazio" aria-busy="true">Carregando…</p>}
      {falhou && <p className="sg-agenda__vazio">Não foi possível carregar a agenda.</p>}
      {eventos !== null && proximos.length === 0 && (
        <p className="sg-agenda__vazio">Nenhum compromisso nos próximos dias.</p>
      )}

      {proximos.length > 0 && (
        <ul className="sg-agenda__lista">
          {proximos.map((e) => (
            <li key={e.chave}>
              <span className="sg-agenda__quando">
                {mesmoDia(e.data, hoje) ? 'Hoje' : formatarDia(e.data)}
                {e.hora && ` · ${e.hora}`}
              </span>
              <span className="sg-agenda__titulo">{e.titulo}</span>
              {e.detalhe && <span className="sg-agenda__detalhe">{e.detalhe}</span>}
            </li>
          ))}
        </ul>
      )}

      <Link to="/bancas" className="sg-painel__link">
        Ver todas as bancas <Icone nome="chevron-right" tamanho={14} />
      </Link>
    </section>
  );
}
