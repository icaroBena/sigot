"""Regras de negócio do UC_003 (Proposta de TCC) e do UC_004 (Vínculo)."""

import re
import unicodedata

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils.html import escape

from core.emails import enfileirar_email
from core.exceptions import ErroDeRegra
from core.models import obter_parametro_int
from core.permissions import PERFIS_DOCENTES
from turmas.models import Matricula

from . import messages
from .models import TrabalhoTcc, VinculoOrientacao


LIMITE_PADRAO = 10


# ---------------------------------------------------------------
# Matrícula do aluno (UC_003, RN01)
# ---------------------------------------------------------------

def matricula_atual(aluno):
    """Matrícula ATIVA mais recente do aluno em turma ativa (ou None)."""
    return (
        Matricula.objects
        .filter(
            id_aluno=aluno,
            status_matricula='ATIVA',
            id_turma__ind_ativo=True,
        )
        .select_related('id_turma', 'id_turma__id_curso', 'id_curso_origem_aluno')
        .order_by('-dt_matricula')
        .first()
    )


# ---------------------------------------------------------------
# Carga docente (UC_004, RN01 e query 8.2)
# ---------------------------------------------------------------

def limite_orientandos():
    return obter_parametro_int('LIMITE_IDEAL_ORIENTANDOS', LIMITE_PADRAO)


def vinculos_orientador_ativos(ano_letivo=None, periodo_letivo=None):
    """Vínculos ORIENTADOR ativos, opcionalmente filtrados pelo período."""
    vinculos = VinculoOrientacao.objects.filter(
        status_vinculo='ATIVO',
        tp_vinculo='ORIENTADOR',
        id_tcc__ind_ativo=True,
    )
    if ano_letivo and periodo_letivo:
        vinculos = vinculos.filter(
            id_tcc__id_matricula__id_turma__ano_letivo=ano_letivo,
            id_tcc__id_matricula__id_turma__periodo_letivo=periodo_letivo,
        )
    return vinculos


def carga_orientador(docente, ano_letivo=None, periodo_letivo=None):
    return vinculos_orientador_ativos(ano_letivo, periodo_letivo).filter(
        id_docente=docente
    ).count()


def docente_apto(docente):
    """Docente ativo, com perfil docente e Lattes (decisão de escopo 4)."""
    if docente is None or not docente.is_active:
        return False

    if not docente.groups.filter(name__in=PERFIS_DOCENTES).exists():
        return False

    perfil = getattr(docente, 'perfil_docente', None)
    return bool(perfil and perfil.url_lattes)


# ---------------------------------------------------------------
# Match por afinidade (UC_005 RN03 + decisão de escopo 3)
# ---------------------------------------------------------------

def normalizar_termo(texto):
    sem_acento = unicodedata.normalize('NFKD', texto or '')
    sem_acento = ''.join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', sem_acento).strip().lower()


def calcular_afinidade(area_aluno, tags_docente):
    """Quantidade de tags do docente que aparecem na área do aluno."""
    area = normalizar_termo(area_aluno)
    if not area:
        return 0

    termos = {t.strip() for t in re.split(r'[,;/|\n]', area) if t.strip()}
    total = 0
    for tag in tags_docente:
        tag_norm = normalizar_termo(tag)
        if tag_norm and (tag_norm in termos or tag_norm in area):
            total += 1
    return total


# ---------------------------------------------------------------
# E-mails (UC_004, P6 / FA01 / FA02)
# ---------------------------------------------------------------

def _link_tcc(tcc):
    return f'{settings.FRONTEND_URL.rstrip("/")}/tccs/{tcc.pk}'


def _corpo_vinculo(tcc, docente, tp_vinculo, alerta, limite):
    aluno = tcc.aluno
    turma = tcc.turma
    curso = tcc.id_matricula.id_curso_origem_aluno
    papel = 'orientador' if tp_vinculo == 'ORIENTADOR' else 'coorientador'

    corpo = (
        f'<p>Olá, {escape(docente.get_full_name() or docente.email)}.</p>'
        f'<p>Você foi indicado(a) como <strong>{papel}</strong> '
        f'de um Trabalho de Conclusão de Curso no SIGOT.</p>'
        f'<ul>'
        f'<li><strong>Discente:</strong> {escape(aluno.get_full_name() or aluno.email)}</li>'
        f'<li><strong>Curso de origem:</strong> {escape(curso.sigla)} - {escape(curso.nome)}</li>'
        f'<li><strong>Nível:</strong> {escape(turma.ind_nivel_tcc)}</li>'
        f'<li><strong>Título:</strong> {escape(tcc.txt_titulo)}</li>'
        f'<li><strong>Área temática:</strong> {escape(tcc.txt_area_interesse)}</li>'
        f'<li><strong>Modalidade:</strong> {escape(tcc.get_tp_modalidade_display())}</li>'
        f'</ul>'
        f'<p><a href="{escape(_link_tcc(tcc))}">Visualizar o trabalho no SIGOT</a></p>'
    )

    if alerta:
        corpo += (
            f'<p><strong>Aviso:</strong> você já atingiu o limite ideal de '
            f'{limite} orientandos neste período letivo. O vínculo foi '
            f'registrado com alerta informativo para a coordenação.</p>'
        )

    return corpo


def _corpo_substituicao(tcc, docente, motivo):
    aluno = tcc.aluno
    return (
        f'<p>Olá, {escape(docente.get_full_name() or docente.email)}.</p>'
        f'<p>Sua orientação do trabalho "{escape(tcc.txt_titulo)}" '
        f'({escape(aluno.get_full_name() or aluno.email)}) foi substituída '
        f'pelo Professor da Disciplina.</p>'
        f'<p><strong>Motivo:</strong> {escape(motivo)}</p>'
    )


# ---------------------------------------------------------------
# Vínculos (UC_004)
# ---------------------------------------------------------------

def vincular(tcc, docente, tp_vinculo, motivo=''):
    """Cria o vínculo, calcula a sobrecarga e enfileira o e-mail.

    RN01: a sobrecarga NUNCA bloqueia; só marca ind_alerta_sobrecarga.
    FE02: docente inativo / sem Lattes -> 422 com MSG05.
    """
    if not docente_apto(docente):
        campo = 'id_orientador' if tp_vinculo == 'ORIENTADOR' else 'id_coorientador'
        raise ErroDeRegra(messages.VINC_MSG05, status_code=422, campo=campo)

    limite = limite_orientandos()
    alerta = False

    if tp_vinculo == 'ORIENTADOR':
        turma = tcc.turma
        carga = carga_orientador(docente, turma.ano_letivo, turma.periodo_letivo)
        alerta = carga >= limite

    vinculo = VinculoOrientacao.objects.create(
        id_tcc=tcc,
        id_docente=docente,
        tp_vinculo=tp_vinculo,
        ind_alerta_sobrecarga=alerta,
        txt_motivo_troca=motivo,
    )

    # RN02: toda vinculação notifica o docente (sempre pela fila).
    enfileirar_email(
        docente.email,
        'SIGOT: indicação de orientação de TCC',
        _corpo_vinculo(tcc, docente, tp_vinculo, alerta, limite),
    )

    return vinculo


def encerrar_vinculo(vinculo, status='ENCERRADO', motivo=''):
    vinculo.status_vinculo = status
    if motivo:
        vinculo.txt_motivo_troca = motivo
    vinculo.save(update_fields=['status_vinculo', 'txt_motivo_troca'])


def trocar_coorientador(tcc, novo):
    """FA2 do UC_003: incluir, trocar ou retirar o coorientador."""
    atual = tcc.vinculo_ativo('COORIENTADOR')

    if atual and novo and atual.id_docente_id == novo.pk:
        return  # nada mudou

    if atual:
        encerrar_vinculo(atual)

    if novo:
        vincular(tcc, novo, 'COORIENTADOR')


def substituir_orientador(tcc, novo, motivo):
    """UC_004, FA02: troca de orientador pelo Professor da Disciplina."""
    atual = tcc.vinculo_ativo('ORIENTADOR')

    if atual and atual.id_docente_id == novo.pk:
        raise ErroDeRegra(messages.M_MESMO_ORIENTADOR, status_code=422, campo='id_docente')

    coorientador = tcc.vinculo_ativo('COORIENTADOR')
    if coorientador and coorientador.id_docente_id == novo.pk:
        raise ErroDeRegra(messages.TCC_M06, status_code=422, campo='id_docente')

    with transaction.atomic():
        if atual:
            encerrar_vinculo(atual, status='SUBSTITUIDO', motivo=motivo)
            enfileirar_email(
                atual.id_docente.email,
                'SIGOT: substituição de orientador de TCC',
                _corpo_substituicao(tcc, atual.id_docente, motivo),
            )

        return vincular(tcc, novo, 'ORIENTADOR', motivo=motivo)


# ---------------------------------------------------------------
# Proposta de TCC (UC_003)
# ---------------------------------------------------------------

def tcc_tem_movimentacao(tcc):
    """UC_003, FA3: o trabalho tem atas homologadas ou banca agendada?

    - Atas (UC_006): atas VALIDADAS do trabalho.
    - Bancas (UC_008): banca AGENDADA, EM_ANDAMENTO ou CONCLUIDA.
    """
    return (
        tcc.atas.filter(status_ata='VALIDADA').exists()
        or tcc.bancas.filter(status_banca__in=['AGENDADA', 'EM_ANDAMENTO', 'CONCLUIDA']).exists()
    )


def criar_tcc(matricula, dados, orientador, coorientador):
    try:
        with transaction.atomic():
            tcc = TrabalhoTcc.objects.create(id_matricula=matricula, **dados)
            vinculo = vincular(tcc, orientador, 'ORIENTADOR')
            if coorientador:
                vincular(tcc, coorientador, 'COORIENTADOR')
    except IntegrityError:
        raise ErroDeRegra(messages.M_TCC_JA_EXISTE, status_code=409)

    return tcc, vinculo


def cancelar_tcc(tcc):
    if tcc_tem_movimentacao(tcc):
        raise ErroDeRegra(messages.M_CANCELAMENTO_BLOQUEADO, status_code=422)

    with transaction.atomic():
        tcc.ind_ativo = False
        tcc.save(update_fields=['ind_ativo', 'ts_modificacao'])
        for vinculo in tcc.vinculos.filter(status_vinculo='ATIVO'):
            encerrar_vinculo(vinculo)
