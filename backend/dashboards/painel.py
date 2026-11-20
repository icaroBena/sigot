"""UC_010 P1-P4: dashboards por perfil (RN01: segregação de visão / RBAC).

Visões:
- ORIENTADOR  (RF10 10.1.1): orientandos ativos (TCC1/TCC2), histórico de
  orientações concluídas, próximas bancas e taxa de desistência.
- DISCIPLINA  (RF10 10.2.1): turmas do professor: alunos, assiduidade das
  atas (semáforo do UC_006) e funil das bancas.
- COORDENADOR (RF10 10.3.1): indicadores do curso: saldo de vagas de
  orientação (capacidade docente - orientandos), alertas de sobrecarga e
  taxa projetada de formandos.
"""

from django.db.models import Count, Q
from django.utils import timezone

from atas.services import assiduidade_da_turma
from bancas.models import BancaDefesa
from tccs.match import docentes_aptos
from tccs.models import TrabalhoTcc, VinculoOrientacao
from tccs.services import limite_orientandos
from turmas.models import Matricula, Turma

from .services import alertas_ativos


VISOES = {
    'ORIENTADOR': ('ORIENTADOR', 'Orientador'),
    'PROFESSOR_DISCIPLINA': ('DISCIPLINA', 'Professor da Disciplina'),
    'COORDENADOR_CURSO': ('COORDENADOR', 'Coordenador de Curso'),
}


def visoes_do_usuario(usuario):
    perfis = set(usuario.groups.values_list('name', flat=True))
    visoes = [{'codigo': c, 'nome': n} for perfil, (c, n) in VISOES.items() if perfil in perfis]
    # Professor da Disciplina e Coordenador também orientam: ganham a visão de orientador.
    if visoes and not any(v['codigo'] == 'ORIENTADOR' for v in visoes):
        visoes.insert(0, {'codigo': 'ORIENTADOR', 'nome': 'Orientador'})
    return visoes


def periodos_disponiveis():
    return [
        {'ano_letivo': a, 'periodo_letivo': p, 'rotulo': f'{a}/{p}'}
        for a, p in Turma.objects.values_list('ano_letivo', 'periodo_letivo').distinct().order_by('-ano_letivo', '-periodo_letivo')
    ]


def periodo_padrao():
    hoje = timezone.localdate()
    atual = (hoje.year, 1 if hoje.month <= 6 else 2)
    disponiveis = [(p['ano_letivo'], p['periodo_letivo']) for p in periodos_disponiveis()]
    if not disponiveis or atual in disponiveis:
        return atual
    return disponiveis[0]


def _por_nivel(queryset, campo_nivel):
    contagem = dict(queryset.values(campo_nivel).annotate(n=Count('id', distinct=True)).values_list(campo_nivel, 'n'))
    return {'TCC1': contagem.get('TCC1', 0), 'TCC2': contagem.get('TCC2', 0)}


# ---------------------------------------------------------------
# Orientador (10.1.1)
# ---------------------------------------------------------------

def painel_orientador(usuario, ano, periodo):
    vinculos = VinculoOrientacao.objects.filter(id_docente=usuario, tp_vinculo='ORIENTADOR')

    ativos = vinculos.filter(
        status_vinculo='ATIVO', id_tcc__ind_ativo=True,
        id_tcc__id_matricula__id_turma__ano_letivo=ano,
        id_tcc__id_matricula__id_turma__periodo_letivo=periodo,
    )
    por_nivel = _por_nivel(ativos, 'id_tcc__id_matricula__id_turma__ind_nivel_tcc')

    concluidas = (
        BancaDefesa.objects
        .filter(status_banca='CONCLUIDA', membros__id_docente_interno=usuario, membros__tp_papel_banca='ORIENTADOR')
        .values('id_tcc__id_matricula__id_turma__ano_letivo', 'id_tcc__id_matricula__id_turma__periodo_letivo')
        .annotate(total=Count('id', distinct=True))
        .order_by('id_tcc__id_matricula__id_turma__ano_letivo', 'id_tcc__id_matricula__id_turma__periodo_letivo')
    )
    historico = [
        {'rotulo': f'{c["id_tcc__id_matricula__id_turma__ano_letivo"]}/{c["id_tcc__id_matricula__id_turma__periodo_letivo"]}', 'valor': c['total']}
        for c in concluidas
    ]

    proximas = (
        BancaDefesa.objects
        .filter(
            status_banca__in=['AGENDADA', 'EM_ANDAMENTO'],
            membros__id_docente_interno=usuario,
            dt_defesa__gte=timezone.localdate(),
        )
        .select_related('id_tcc__id_matricula__id_aluno')
        .distinct()
        .order_by('dt_defesa', 'hr_inicio')[:5]
    )

    # Desistência: orientações (exceto trocas de orientador) cujo TCC foi
    # cancelado ou cuja matrícula foi removida.
    historico_total = vinculos.exclude(status_vinculo='SUBSTITUIDO')
    desistentes = historico_total.filter(
        Q(id_tcc__ind_ativo=False) | Q(id_tcc__id_matricula__status_matricula='REMOVIDA')
    ).count()
    total = historico_total.count()

    return {
        'kpis': [
            {'codigo': 'orientandos_ativos', 'rotulo': 'Orientandos ativos no período', 'valor': por_nivel['TCC1'] + por_nivel['TCC2'],
             'detalhe': f'TCC1: {por_nivel["TCC1"]} · TCC2: {por_nivel["TCC2"]}'},
            {'codigo': 'orientacoes_concluidas', 'rotulo': 'Orientações concluídas (histórico)', 'valor': sum(h['valor'] for h in historico)},
            {'codigo': 'taxa_desistencia', 'rotulo': 'Taxa de desistência histórica', 'valor': round(desistentes * 100 / total, 1) if total else 0,
             'unidade': '%', 'detalhe': f'{desistentes} de {total} orientações'},
            {'codigo': 'limite', 'rotulo': 'Limite ideal de orientandos', 'valor': limite_orientandos()},
        ],
        'graficos': [
            {'titulo': 'Orientandos ativos por nível', 'itens': [{'rotulo': k, 'valor': v} for k, v in por_nivel.items()]},
            {'titulo': 'Orientações concluídas por período', 'itens': historico},
        ],
        'proximas_bancas': [
            {'id': b.pk, 'dt_defesa': b.dt_defesa, 'hr_inicio': b.hr_inicio, 'aluno': b.id_tcc.aluno.get_full_name() or b.id_tcc.aluno.email,
             'titulo': b.id_tcc.txt_titulo, 'local': b.txt_local_link}
            for b in proximas
        ],
    }


# ---------------------------------------------------------------
# Professor da Disciplina (10.2.1)
# ---------------------------------------------------------------

def painel_disciplina(usuario, ano, periodo):
    turmas = Turma.objects.filter(id_docente_resp=usuario, ind_ativo=True, ano_letivo=ano, periodo_letivo=periodo)
    matriculas = Matricula.objects.filter(id_turma__in=turmas, status_matricula='ATIVA')

    faixas = {'REGULAR': 0, 'ATENCAO': 0, 'CRITICO': 0}
    for turma in turmas:
        for linha in assiduidade_da_turma(turma):
            faixas[linha['faixa']] += 1

    bancas = BancaDefesa.objects.filter(id_tcc__id_matricula__id_turma__in=turmas)
    funil = dict(bancas.values('status_banca').annotate(n=Count('id')).values_list('status_banca', 'n'))
    com_banca = bancas.exclude(status_banca='CANCELADA').values('id_tcc').distinct().count()
    tccs = TrabalhoTcc.objects.filter(id_matricula__in=matriculas, ind_ativo=True).count()

    return {
        'kpis': [
            {'codigo': 'turmas', 'rotulo': 'Turmas no período', 'valor': turmas.count()},
            {'codigo': 'alunos', 'rotulo': 'Alunos enturmados', 'valor': matriculas.count()},
            {'codigo': 'propostas', 'rotulo': 'Propostas de TCC cadastradas', 'valor': tccs},
            {'codigo': 'risco', 'rotulo': 'Alunos em risco (+30 dias sem ata)', 'valor': faixas['CRITICO'], 'alerta': faixas['CRITICO'] > 0},
        ],
        'graficos': [
            {'titulo': 'Assiduidade das atas', 'itens': [
                {'rotulo': 'Regular (até 15 dias)', 'valor': faixas['REGULAR'], 'cor': 'success'},
                {'rotulo': 'Atenção (16 a 30 dias)', 'valor': faixas['ATENCAO'], 'cor': 'warning'},
                {'rotulo': 'Risco crítico', 'valor': faixas['CRITICO'], 'cor': 'danger'},
            ]},
            {'titulo': 'Funil das bancas', 'itens': [
                {'rotulo': 'Sem banca', 'valor': max(tccs - com_banca, 0), 'cor': 'secondary'},
                {'rotulo': 'Agendadas', 'valor': funil.get('AGENDADA', 0), 'cor': 'primary'},
                {'rotulo': 'Em andamento', 'valor': funil.get('EM_ANDAMENTO', 0), 'cor': 'info'},
                {'rotulo': 'Concluídas', 'valor': funil.get('CONCLUIDA', 0), 'cor': 'success'},
            ]},
        ],
        'turmas': [
            {'id': t.pk, 'cod_turma': t.cod_turma, 'nivel': t.ind_nivel_tcc,
             'alunos': matriculas.filter(id_turma=t).count()}
            for t in turmas
        ],
    }


# ---------------------------------------------------------------
# Coordenador de Curso (10.3.1)
# ---------------------------------------------------------------

def painel_coordenador(usuario, ano, periodo, id_curso=None):
    curso_id = id_curso or usuario.id_curso_origem_id  # curso associado ao coordenador
    turmas = Turma.objects.filter(ind_ativo=True, ano_letivo=ano, periodo_letivo=periodo)
    if curso_id:
        turmas = turmas.filter(id_curso_id=curso_id)
    matriculas = Matricula.objects.filter(id_turma__in=turmas, status_matricula='ATIVA')

    orientandos = VinculoOrientacao.objects.filter(
        tp_vinculo='ORIENTADOR', status_vinculo='ATIVO', id_tcc__ind_ativo=True,
        id_tcc__id_matricula__in=matriculas,
    ).count()
    limite = limite_orientandos()
    docentes = docentes_aptos().count()
    capacidade = docentes * limite
    sem_orientador = matriculas.count() - orientandos

    # Taxa projetada de formandos: alunos de TCC2 com banca aprovada ou marcada.
    tcc2 = matriculas.filter(id_turma__ind_nivel_tcc='TCC2')
    formandos = tcc2.filter(
        Q(trabalhos__bancas__status_banca='CONCLUIDA', trabalhos__bancas__ind_resultado__in=['APROVADO', 'APROVADO_COM_RESSALVAS'])
        | Q(trabalhos__bancas__status_banca__in=['AGENDADA', 'EM_ANDAMENTO'])
    ).distinct().count()
    total_tcc2 = tcc2.count()

    alertas = [
        a for a in alertas_ativos()
        if a['ano_letivo'] == ano and a['periodo_letivo'] == periodo
    ]

    return {
        'id_curso': curso_id,
        'kpis': [
            {'codigo': 'alunos', 'rotulo': 'Alunos matriculados', 'valor': matriculas.count(),
             'detalhe': f'TCC1: {matriculas.filter(id_turma__ind_nivel_tcc="TCC1").count()} · TCC2: {total_tcc2}'},
            {'codigo': 'saldo_vagas', 'rotulo': 'Saldo de vagas de orientação', 'valor': capacidade - orientandos,
             'detalhe': f'{docentes} docentes aptos × {limite} = {capacidade} vagas; {orientandos} ocupadas'},
            {'codigo': 'sem_orientador', 'rotulo': 'Alunos sem orientador', 'valor': sem_orientador, 'alerta': sem_orientador > 0},
            {'codigo': 'formandos', 'rotulo': 'Taxa projetada de formandos (TCC2)', 'unidade': '%',
             'valor': round(formandos * 100 / total_tcc2, 1) if total_tcc2 else 0, 'detalhe': f'{formandos} de {total_tcc2}'},
        ],
        'graficos': [
            {'titulo': 'Demanda por orientação × capacidade docente', 'itens': [
                {'rotulo': 'Demanda (alunos)', 'valor': matriculas.count(), 'cor': 'primary'},
                {'rotulo': 'Orientandos vinculados', 'valor': orientandos, 'cor': 'success'},
                {'rotulo': 'Capacidade ideal', 'valor': capacidade, 'cor': 'secondary'},
            ]},
        ],
        'alertas_sobrecarga': alertas,
    }


def resumo(usuario, visao, ano, periodo, id_curso=None):
    if visao == 'DISCIPLINA':
        dados = painel_disciplina(usuario, ano, periodo)
    elif visao == 'COORDENADOR':
        dados = painel_coordenador(usuario, ano, periodo, id_curso)
    else:
        dados = painel_orientador(usuario, ano, periodo)
    return {
        'visao': visao,
        'visoes': visoes_do_usuario(usuario),
        'ano_letivo': ano,
        'periodo_letivo': periodo,
        'periodos': periodos_disponiveis(),
        **dados,
    }
