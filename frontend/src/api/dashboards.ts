import { api } from './client';

// UC_010 / UC_004 A1.4: alertas de sobrecarga docente.
export interface AlertaSobrecarga {
  id_docente: number;
  nome_docente: string;
  email_docente: string;
  ano_letivo: number;
  periodo_letivo: number;
  qtd_orientandos: number;
  limite: number;
  mensagem: string;
}

export interface PainelSobrecarga {
  meus_alertas: AlertaSobrecarga[];
  docentes_em_sobrecarga: AlertaSobrecarga[] | null; // só gestores
}

// UC_010 P2-P4: dashboard por perfil
export interface Kpi {
  codigo: string;
  rotulo: string;
  valor: number;
  unidade?: string;
  detalhe?: string;
  alerta?: boolean;
}

export interface Grafico {
  titulo: string;
  itens: { rotulo: string; valor: number; cor?: string }[];
}

export interface ResumoDashboard {
  visao: 'ORIENTADOR' | 'DISCIPLINA' | 'COORDENADOR';
  visoes: { codigo: string; nome: string }[];
  ano_letivo: number;
  periodo_letivo: number;
  periodos: { ano_letivo: number; periodo_letivo: number; rotulo: string }[];
  kpis: Kpi[];
  graficos: Grafico[];
  proximas_bancas?: { id: number; dt_defesa: string; hr_inicio: string; aluno: string; titulo: string; local: string }[];
  turmas?: { id: number; cod_turma: string; nivel: string; alunos: number }[];
  alertas_sobrecarga?: AlertaSobrecarga[];
  id_curso?: number | null;
}

// UC_010 FA01: relatórios
export interface DadosRelatorio {
  tipo: number;
  titulo: string;
  colunas: string[];
  linhas: (string | number)[][];
  mensagem: string;
}

export type FiltrosRelatorio = Record<string, string | number | undefined>;

function limpar(filtros: FiltrosRelatorio) {
  return Object.fromEntries(Object.entries(filtros).filter(([, v]) => v !== '' && v !== undefined));
}

export const dashboardsApi = {
  alertasSobrecarga: () =>
    api.get<PainelSobrecarga>('/dashboards/alertas-sobrecarga/').then((r) => r.data),

  resumo: (params: FiltrosRelatorio) =>
    api.get<ResumoDashboard>('/dashboards/resumo/', { params: limpar(params) }).then((r) => r.data),

  relatorio: (params: FiltrosRelatorio) =>
    api.get<DadosRelatorio>('/relatorios/dados/', { params: limpar(params) }).then((r) => r.data),

  // A1.4: baixa o arquivo (JWT no cabeçalho, por isso via axios + blob).
  exportar: async (params: FiltrosRelatorio) => {
    const resposta = await api.get('/relatorios/exportar/', { params: limpar(params), responseType: 'blob' });
    const disposicao = String(resposta.headers['content-disposition'] ?? '');
    const nome = /filename="?([^";]+)"?/.exec(disposicao)?.[1] ?? 'relatorio';
    const link = document.createElement('a');
    link.href = URL.createObjectURL(resposta.data);
    link.download = nome;
    link.click();
    URL.revokeObjectURL(link.href);
  },
};
