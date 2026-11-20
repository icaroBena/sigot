"""UC_010 FA01: os 5 relatórios gerenciais oficiais (RF10 10.4.1).

Cada relatório devolve {'titulo', 'colunas', 'linhas'}; a exportação monta
CSV (Excel pt-BR: UTF-8 com BOM e ';') ou PDF institucional (ReportLab).
"""

import csv
import io
from decimal import Decimal

from django.db.models import Count, Q
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import cm
from reportlab.platypus import Spacer

from bancas import documentos as docs
from bancas.models import BancaDefesa, DocumentoEmitido, MembroBanca
from core.models import Curso
from tccs.models import TrabalhoTcc, VinculoOrientacao
from tccs.services import limite_orientandos
from turmas.models import Matricula


TIPOS = {
    1: 'Total de alunos matriculados versus total de defesas realizadas por período letivo',
    2: 'Quantitativo de defesas realizadas segmentadas por curso',
    3: 'Proporção comparativa entre Monografias e Artigos Publicados',
    4: 'Quantidade de orientandos por docente (TCC1 e TCC2)',
    5: 'Histórico individual de participação em bancas examinadoras',
}


class Filtros:
    def __init__(self, ano=None, periodo=None, id_curso=None, id_docente=None, ano_inicial=None, turmas_do_professor=None):
        self.ano = ano
        self.periodo = periodo
        self.id_curso = id_curso
        self.id_docente = id_docente
        self.ano_inicial = ano_inicial
        self.turmas_do_professor = turmas_do_professor  # escopo do Professor da Disciplina

    def turma(self, prefixo):
        """Filtro Q sobre a turma, a partir do caminho `prefixo` (ex.: 'id_turma')."""
        q = Q()
        if self.ano:
            q &= Q(**{f'{prefixo}__ano_letivo': self.ano})
        if self.periodo:
            q &= Q(**{f'{prefixo}__periodo_letivo': self.periodo})
        if self.id_curso:
            q &= Q(**{f'{prefixo}__id_curso_id': self.id_curso})
        if self.turmas_do_professor is not None:
            q &= Q(**{f'{prefixo}__id_docente_resp_id': self.turmas_do_professor})
        return q


def _pct(parte, total):
    return f'{Decimal(parte * 100) / Decimal(total):.2f}'.replace('.', ',') if total else '0,00'


def relatorio_01(f):
    """Matriculados × defesas realizadas por período letivo."""
    matriculas = (
        Matricula.objects.filter(f.turma('id_turma'))
        .values('id_turma__ano_letivo', 'id_turma__periodo_letivo')
        .annotate(n=Count('id'))
    )
    defesas = (
        BancaDefesa.objects.filter(f.turma('id_tcc__id_matricula__id_turma'), status_banca='CONCLUIDA')
        .values('id_tcc__id_matricula__id_turma__ano_letivo', 'id_tcc__id_matricula__id_turma__periodo_letivo')
        .annotate(n=Count('id'))
    )
    por_periodo = {}
    for m in matriculas:
        por_periodo.setdefault((m['id_turma__ano_letivo'], m['id_turma__periodo_letivo']), [0, 0])[0] = m['n']
    for d in defesas:
        chave = (d['id_tcc__id_matricula__id_turma__ano_letivo'], d['id_tcc__id_matricula__id_turma__periodo_letivo'])
        por_periodo.setdefault(chave, [0, 0])[1] = d['n']

    linhas = [
        [f'{a}/{p}', mat, dfs, _pct(dfs, mat)]
        for (a, p), (mat, dfs) in sorted(por_periodo.items())
    ]
    return ['Período letivo', 'Matriculados', 'Defesas realizadas', '% de defesas'], linhas


def relatorio_02(f):
    """Defesas por curso de ORIGEM do aluno (RN02: id_curso_origem_aluno)."""
    filtro = f.turma('id_tcc__id_matricula__id_turma')
    if f.id_curso:  # aqui o curso filtra a ORIGEM do aluno, não a turma
        filtro = Filtros(f.ano, f.periodo, None, turmas_do_professor=f.turmas_do_professor).turma('id_tcc__id_matricula__id_turma')
        filtro &= Q(id_tcc__id_matricula__id_curso_origem_aluno_id=f.id_curso)

    dados = (
        BancaDefesa.objects.filter(filtro, status_banca='CONCLUIDA')
        .values('id_tcc__id_matricula__id_curso_origem_aluno__sigla', 'id_tcc__id_matricula__id_curso_origem_aluno__nome')
        .annotate(
            total=Count('id'),
            aprovados=Count('id', filter=Q(ind_resultado__in=['APROVADO', 'APROVADO_COM_RESSALVAS'])),
            reprovados=Count('id', filter=Q(ind_resultado='REPROVADO')),
        )
        .order_by('id_tcc__id_matricula__id_curso_origem_aluno__sigla')
    )
    linhas = [
        [d['id_tcc__id_matricula__id_curso_origem_aluno__sigla'], d['id_tcc__id_matricula__id_curso_origem_aluno__nome'],
         d['total'], d['aprovados'], d['reprovados']]
        for d in dados
    ]
    return ['Sigla', 'Curso de origem', 'Defesas', 'Aprovados', 'Reprovados'], linhas


def relatorio_03(f):
    """Proporção Monografia × Artigo (a submeter / publicado) — query 8.1."""
    dados = (
        TrabalhoTcc.objects.filter(f.turma('id_matricula__id_turma'), ind_ativo=True)
        .values('tp_modalidade', 'st_artigo')
        .annotate(total=Count('id'))
    )
    total = sum(d['total'] for d in dados)
    rotulo = {('MONOGRAFIA', ''): 'Monografia', ('ARTIGO', 'A_SUBMETER'): 'Artigo a submeter', ('ARTIGO', 'PUBLICADO'): 'Artigo publicado'}
    linhas = [
        [rotulo.get((d['tp_modalidade'], d['st_artigo']), d['tp_modalidade']), d['total'], _pct(d['total'], total)]
        for d in sorted(dados, key=lambda d: (d['tp_modalidade'], d['st_artigo']))
    ]
    return ['Modalidade', 'Trabalhos', 'Percentual (%)'], linhas


def relatorio_04(f):
    """Orientandos por docente, TCC1 × TCC2, com sobrecarga — query 8.2."""
    limite = limite_orientandos()
    dados = (
        VinculoOrientacao.objects
        .filter(f.turma('id_tcc__id_matricula__id_turma'), tp_vinculo='ORIENTADOR', status_vinculo='ATIVO', id_tcc__ind_ativo=True)
        .values('id_docente', 'id_docente__first_name', 'id_docente__last_name', 'id_docente__email')
        .annotate(
            tcc1=Count('id', filter=Q(id_tcc__id_matricula__id_turma__ind_nivel_tcc='TCC1')),
            tcc2=Count('id', filter=Q(id_tcc__id_matricula__id_turma__ind_nivel_tcc='TCC2')),
            total=Count('id'),
        )
        .order_by('-total', 'id_docente__first_name')
    )
    linhas = [
        [
            f'{d["id_docente__first_name"]} {d["id_docente__last_name"]}'.strip() or d['id_docente__email'],
            d['tcc1'], d['tcc2'], d['total'],
            'SIM' if d['total'] >= limite else 'não',
        ]
        for d in dados
    ]
    return ['Docente', 'TCC1', 'TCC2', 'Total', f'Sobrecarga (≥ {limite})'], linhas


def relatorio_05(f):
    """Histórico de participação em bancas (concluídas) de um docente."""
    membros = (
        MembroBanca.objects
        .filter(id_docente_interno_id=f.id_docente, id_banca__status_banca='CONCLUIDA')
        .filter(f.turma('id_banca__id_tcc__id_matricula__id_turma'))
        .select_related('id_banca__id_tcc__id_matricula__id_aluno', 'id_banca__id_tcc__id_matricula__id_curso_origem_aluno')
        .order_by('-id_banca__dt_defesa')
    )
    if f.ano_inicial:
        membros = membros.filter(id_banca__dt_defesa__year__gte=f.ano_inicial)

    linhas = []
    for m in membros:
        banca = m.id_banca
        tcc = banca.id_tcc
        linhas.append([
            banca.dt_defesa.strftime('%d/%m/%Y'),
            tcc.aluno.get_full_name() or tcc.aluno.email,
            tcc.txt_titulo,
            tcc.id_matricula.id_curso_origem_aluno.sigla,
            tcc.turma.ind_nivel_tcc,
            m.get_tp_papel_banca_display(),
        ])
    return ['Data', 'Aluno', 'Título do trabalho', 'Curso', 'Nível', 'Papel na banca'], linhas


GERADORES = {1: relatorio_01, 2: relatorio_02, 3: relatorio_03, 4: relatorio_04, 5: relatorio_05}


def gerar(tipo, filtros):
    colunas, linhas = GERADORES[tipo](filtros)
    return {'tipo': tipo, 'titulo': TIPOS[tipo], 'colunas': colunas, 'linhas': linhas}


def descrever_filtros(filtros, nome_docente=None):
    partes = []
    if filtros.ano:
        partes.append(f'Período: {filtros.ano}/{filtros.periodo}' if filtros.periodo else f'Ano: {filtros.ano}')
    if filtros.ano_inicial:
        partes.append(f'Desde {filtros.ano_inicial}')
    if filtros.id_curso:
        curso = Curso.objects.filter(pk=filtros.id_curso).first()
        partes.append(f'Curso: {curso.sigla if curso else filtros.id_curso}')
    if nome_docente:
        partes.append(f'Docente: {nome_docente}')
    return ' · '.join(partes) or 'Todos os períodos e cursos'


# ---------------------------------------------------------------
# Exportação
# ---------------------------------------------------------------

def para_csv(dados):
    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=';')
    escritor.writerow(dados['colunas'])
    escritor.writerows(dados['linhas'])
    return ('﻿' + saida.getvalue()).encode('utf-8')  # BOM: acentos certos no Excel


def para_pdf(dados, descricao, docente=None):
    """PDF institucional. R05 recebe código de verificação (RN03)."""
    codigo = docs.gerar_codigo() if dados['tipo'] == 5 else None

    historia = docs._cabecalho(f'RELATÓRIO {dados["tipo"]:02d} — {dados["titulo"].upper()}')
    historia += [docs._p(descricao, docs.SUBTITULO), Spacer(1, 0.4 * cm)]
    largura = (landscape(A4)[0] - 4 * cm) / len(dados['colunas'])
    linhas = [dados['colunas']] + [[docs._p(c) for c in linha] for linha in dados['linhas']]
    historia.append(docs._tabela(linhas, [largura] * len(dados['colunas'])))

    if codigo:
        historia += docs._rodape(codigo)
    else:
        historia += [Spacer(1, 0.6 * cm), docs._p('Relatório gerado pelo SIGOT (UEA/EST).', docs.RODAPE)]

    buffer = io.BytesIO()
    from reportlab.platypus import SimpleDocTemplate

    SimpleDocTemplate(
        buffer, pagesize=landscape(A4),
        leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.5 * cm, bottomMargin=1.5 * cm,
        title=dados['titulo'], author='SIGOT - UEA/EST',
    ).build(historia)
    conteudo = buffer.getvalue()

    if codigo:
        import hashlib

        caminho = docs._gravar(conteudo, 'historicos', f'historico_bancas_{docente.pk}_{codigo}.pdf')
        DocumentoEmitido.objects.create(
            tp_documento='HISTORICO_BANCAS',
            id_docente=docente,
            cod_verificacao=codigo,
            hash_sha256=hashlib.sha256(conteudo).hexdigest(),
            arquivo=caminho,
            txt_resumo=f'{len(dados["linhas"])} participação(ões) em bancas. {descricao}'[:300],
        )
    return conteudo, codigo
