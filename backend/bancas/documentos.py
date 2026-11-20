"""UC_009 P6/P7: Ata de Avaliação e Declarações de Participação em PDF.

Autenticidade: cada documento recebe um código de verificação (impresso no
rodapé) e o SHA-256 do arquivo é guardado em tb_documento_emitido. A página
pública /verificar/{código} mostra os dados e permite conferir o arquivo.

PDF com ReportLab (Python puro; o WeasyPrint exigiria GTK no Windows).
"""

import hashlib
import io
import secrets
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape

from .models import DocumentoEmitido


ALFABETO = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
RESULTADO_TEXTO = {
    'APROVADO': 'APROVADO',
    'APROVADO_COM_RESSALVAS': 'APROVADO COM RESSALVAS',
    'REPROVADO': 'REPROVADO',
}

_estilos = getSampleStyleSheet()
TITULO = ParagraphStyle('Titulo', parent=_estilos['Title'], fontSize=15, spaceAfter=4)
SUBTITULO = ParagraphStyle('Sub', parent=_estilos['Normal'], alignment=TA_CENTER, fontSize=9, textColor=colors.grey)
NORMAL = ParagraphStyle('Corpo', parent=_estilos['Normal'], fontSize=10, leading=14, alignment=TA_JUSTIFY)
SECAO = ParagraphStyle('Secao', parent=_estilos['Heading4'], spaceBefore=8, spaceAfter=4)
RODAPE = ParagraphStyle('Rodape', parent=_estilos['Normal'], fontSize=8, textColor=colors.grey, alignment=TA_CENTER)


def gerar_codigo():
    while True:
        bloco = lambda: ''.join(secrets.choice(ALFABETO) for _ in range(4))  # noqa: E731
        codigo = f'{bloco()}-{bloco()}-{bloco()}'
        if not DocumentoEmitido.objects.filter(cod_verificacao=codigo).exists():
            return codigo


def url_verificacao(codigo):
    return f'{settings.FRONTEND_URL.rstrip("/")}/verificar/{codigo}'


def _p(texto, estilo=NORMAL):
    return Paragraph(escape(str(texto)), estilo)


def _decimal(valor):
    return f'{Decimal(valor):.2f}'.replace('.', ',') if valor is not None else '—'


def _cabecalho(titulo):
    return [
        _p('UNIVERSIDADE DO ESTADO DO AMAZONAS — ESCOLA SUPERIOR DE TECNOLOGIA', SUBTITULO),
        _p('SIGOT — Sistema de Governança de TCC', SUBTITULO),
        Spacer(1, 0.4 * cm),
        _p(titulo, TITULO),
        Spacer(1, 0.3 * cm),
    ]


def _rodape(codigo):
    return [
        Spacer(1, 0.8 * cm),
        _p(
            f'Documento emitido eletronicamente pelo SIGOT em {datetime.now():%d/%m/%Y %H:%M}. '
            f'Código de verificação: {codigo}. Confira a autenticidade em {url_verificacao(codigo)}',
            RODAPE,
        ),
    ]


def _tabela(linhas, larguras, cabecalho=True):
    tabela = Table(linhas, colWidths=larguras, repeatRows=1 if cabecalho else 0)
    estilo = [
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]
    if cabecalho:
        estilo += [('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8f2ea')), ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold')]
    tabela.setStyle(TableStyle(estilo))
    return tabela


def _gravar(conteudo, pasta, nome):
    destino = Path(settings.MEDIA_ROOT) / 'documentos' / pasta
    destino.mkdir(parents=True, exist_ok=True)
    (destino / nome).write_bytes(conteudo)
    return f'documentos/{pasta}/{nome}'


def _renderizar(historia):
    buffer = io.BytesIO()
    SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
        title='SIGOT', author='SIGOT - UEA/EST',
    ).build(historia)
    return buffer.getvalue()


def _registrar(tp, banca, conteudo, pasta, nome, codigo, membro=None):
    caminho = _gravar(conteudo, pasta, nome)
    return DocumentoEmitido.objects.create(
        tp_documento=tp,
        id_banca=banca,
        id_membro_banca=membro,
        cod_verificacao=codigo,
        hash_sha256=hashlib.sha256(conteudo).hexdigest(),
        arquivo=caminho,
    )


# ---------------------------------------------------------------
# Ata de Avaliação (P6)
# ---------------------------------------------------------------

def emitir_ata(banca, medias_por_criterio):
    tcc = banca.id_tcc
    aluno = tcc.aluno
    turma = tcc.turma
    codigo = gerar_codigo()

    modalidade = tcc.get_tp_modalidade_display()
    if tcc.tp_modalidade == 'ARTIGO' and tcc.st_artigo:
        modalidade += f' ({tcc.get_st_artigo_display()})'

    dados = [
        ['Discente', aluno.get_full_name() or aluno.email],
        ['Matrícula', aluno.matricula or '—'],
        ['Curso de origem', tcc.id_matricula.id_curso_origem_aluno.nome],
        ['Turma / Nível', f'{turma.cod_turma} — {turma.ind_nivel_tcc} ({turma.ano_letivo}/{turma.periodo_letivo})'],
        ['Título', tcc.txt_titulo + (f': {tcc.txt_subtitulo}' if tcc.txt_subtitulo else '')],
        ['Modalidade', modalidade],
        ['Data e horário', f'{banca.dt_defesa:%d/%m/%Y}, das {banca.hr_inicio:%H:%M} às {banca.hr_fim:%H:%M}'],
        ['Local', banca.txt_local_link],
        ['Instrumento', f'{banca.id_instrumento_aval.nom_instrumento} (v{banca.id_instrumento_aval.nr_versao})'],
    ]

    membros = list(banca.membros.select_related('id_docente_interno__perfil_docente', 'id_avaliador_externo'))
    linhas_membros = [['Examinador', 'Papel', 'Instituição', 'Nota']] + [
        [_p(m.nome), m.get_tp_papel_banca_display(), _instituicao(m), _decimal(m.vl_nota_individual)]
        for m in membros
    ]
    linhas_criterios = [['Critério', 'Peso', 'Nota máx.', 'Média da banca']] + [
        [_p(c['nom_criterio']), _decimal(c['vl_peso']), _decimal(c['vl_nota_max']), _decimal(c['media'])]
        for c in medias_por_criterio
    ]

    historia = _cabecalho('ATA DE AVALIAÇÃO DE DEFESA DE TCC')
    historia += [_tabela([[_p(a), _p(b)] for a, b in dados], [4 * cm, 13 * cm], cabecalho=False)]
    historia += [_p('Composição da banca e notas individuais', SECAO), _tabela(linhas_membros, [7 * cm, 4 * cm, 4 * cm, 2 * cm])]
    historia += [_p('Notas por critério (média dos examinadores)', SECAO), _tabela(linhas_criterios, [9 * cm, 2.5 * cm, 2.5 * cm, 3 * cm])]
    historia += [
        _p('Resultado', SECAO),
        _p(
            f'Média final: {_decimal(banca.vl_media_final)} — Resultado: '
            f'{RESULTADO_TEXTO.get(banca.ind_resultado, banca.ind_resultado)}.'
        ),
    ]
    if banca.txt_ressalvas:
        historia += [_p('Ressalvas / correções recomendadas', SECAO), _p(banca.txt_ressalvas)]

    pareceres = [m for m in membros if m.txt_parecer_avaliador]
    if pareceres:
        historia.append(_p('Pareceres dos examinadores', SECAO))
        historia += [_p(f'{m.nome}: {m.txt_parecer_avaliador}') for m in pareceres]

    historia += _rodape(codigo)
    conteudo = _renderizar(historia)
    return _registrar('ATA', banca, conteudo, 'atas', f'ata_banca_{banca.pk}_{codigo}.pdf', codigo), conteudo


def _instituicao(membro):
    if membro.id_avaliador_externo_id:
        return membro.id_avaliador_externo.instituicao_origem
    return 'UEA'


def _titulacao(membro):
    if membro.id_avaliador_externo_id:
        return membro.id_avaliador_externo.get_titulacao_display()
    perfil = getattr(membro.id_docente_interno, 'perfil_docente', None)
    return perfil.titulacao if perfil and perfil.titulacao else ''


# ---------------------------------------------------------------
# Declaração de Participação em Banca (P7 / RN02)
# ---------------------------------------------------------------

def carga_horaria(banca):
    inicio = datetime.combine(banca.dt_defesa, banca.hr_inicio)
    fim = datetime.combine(banca.dt_defesa, banca.hr_fim)
    minutos = int((fim - inicio).total_seconds() // 60)
    horas, resto = divmod(minutos, 60)
    return f'{horas}h{resto:02d}min' if resto else f'{horas}h'


def emitir_declaracao(banca, membro):
    tcc = banca.id_tcc
    codigo = gerar_codigo()
    titulacao = _titulacao(membro)
    quem = f'{titulacao} {membro.nome}'.strip()

    historia = _cabecalho('DECLARAÇÃO DE PARTICIPAÇÃO EM BANCA EXAMINADORA')
    historia += [
        Spacer(1, 0.6 * cm),
        _p(
            f'Declaramos, para os devidos fins, que {quem} ({_instituicao(membro)}) participou, '
            f'na condição de {membro.get_tp_papel_banca_display().lower()}, da banca examinadora '
            f'de defesa do Trabalho de Conclusão de Curso intitulado "{tcc.txt_titulo}", '
            f'de autoria de {tcc.aluno.get_full_name() or tcc.aluno.email}, nível '
            f'{tcc.turma.ind_nivel_tcc}, realizada em {banca.dt_defesa:%d/%m/%Y}, das '
            f'{banca.hr_inicio:%H:%M} às {banca.hr_fim:%H:%M}, em {banca.txt_local_link}, '
            f'com carga horária de {carga_horaria(banca)}.'
        ),
        Spacer(1, 0.6 * cm),
        _p(f'Manaus, {banca.dt_consolidacao or datetime.now():%d/%m/%Y}.'),
    ]
    historia += _rodape(codigo)
    conteudo = _renderizar(historia)
    nome = f'declaracao_banca_{banca.pk}_membro_{membro.pk}_{codigo}.pdf'
    return _registrar('DECLARACAO', banca, conteudo, 'declaracoes', nome, codigo, membro=membro), conteudo
