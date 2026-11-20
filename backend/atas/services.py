"""Regras de negócio do UC_006 (atas de orientação e assiduidade)."""

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Max, Q
from django.utils import timezone
from django.utils.html import escape
from rest_framework.exceptions import PermissionDenied

from core.emails import enfileirar_email
from core.exceptions import ErroDeRegra
from turmas.models import Matricula

from . import messages
from .models import AtaReuniao


LIMITE_REGULAR = 15   # RN03: reunião nos últimos 15 dias
LIMITE_ATENCAO = 30   # RN03: 16 a 30 dias; acima disso, risco crítico


# ---------------------------------------------------------------
# Validações
# ---------------------------------------------------------------

def validar_data_reuniao(dt_reuniao, turma):
    """RN01 do UC_006 (vale no cadastro e na edição).

    1. FE01: a ata documenta reunião já ocorrida -> sem data futura (MSG04).
    2. Dentro do período letivo da turma, quando a turma tem as datas
       (dt_inicio_letivo / dt_fim_letivo). Turmas antigas sem as datas
       só passam pela regra 1.
    """
    if dt_reuniao > timezone.localdate():
        raise ErroDeRegra(messages.ATA_MSG04, status_code=422, campo='dt_reuniao')

    inicio, fim = turma.dt_inicio_letivo, turma.dt_fim_letivo
    if inicio and fim and not (inicio <= dt_reuniao <= fim):
        raise ErroDeRegra(
            messages.M_FORA_PERIODO.format(
                INICIO=inicio.strftime('%d/%m/%Y'),
                FIM=fim.strftime('%d/%m/%Y'),
            ),
            status_code=422,
            campo='dt_reuniao',
        )


def orientador_do_tcc(tcc):
    vinculo = tcc.vinculo_ativo('ORIENTADOR')
    return vinculo.id_docente if vinculo else None


def exigir_autor(usuario, tcc):
    if tcc.id_matricula.id_aluno_id != usuario.id:
        raise PermissionDenied(messages.M_SOMENTE_AUTOR)


def exigir_orientador_titular(usuario, ata):
    """RNF Segurança: só o orientador titular homologa."""
    orientador = orientador_do_tcc(ata.id_tcc)
    if orientador is None or orientador.pk != usuario.id:
        raise PermissionDenied(messages.M_SOMENTE_ORIENTADOR)


# ---------------------------------------------------------------
# E-mails
# ---------------------------------------------------------------

def _link(ata):
    return f'{settings.FRONTEND_URL.rstrip("/")}/tccs/{ata.id_tcc_id}'


def _corpo_ata(ata, saudacao, introducao):
    return (
        f'<p>Olá, {escape(saudacao)}.</p>'
        f'<p>{introducao}</p>'
        f'<ul>'
        f'<li><strong>Trabalho:</strong> {escape(ata.id_tcc.txt_titulo)}</li>'
        f'<li><strong>Data do encontro:</strong> {ata.dt_reuniao:%d/%m/%Y}</li>'
        f'</ul>'
        f'<p><strong>Pauta/Resumo:</strong><br>{escape(ata.txt_pauta_resumo)}</p>'
        f'<p><strong>Próximos passos:</strong><br>{escape(ata.txt_proximos_passos)}</p>'
        f'<p><a href="{escape(_link(ata))}">Abrir no SIGOT</a></p>'
    )


def _nome(usuario):
    return usuario.get_full_name() or usuario.email


def notificar_registro(ata, orientador):
    """P7: íntegra da ata para o aluno e para o orientador (com link)."""
    aluno = ata.id_tcc.aluno

    enfileirar_email(
        aluno.email,
        'SIGOT: ata de orientação registrada',
        _corpo_ata(ata, _nome(aluno), 'Sua ata de reunião de orientação foi registrada.'),
    )
    enfileirar_email(
        orientador.email,
        'SIGOT: nova ata de orientação para validar',
        _corpo_ata(
            ata,
            _nome(orientador),
            f'{escape(_nome(aluno))} registrou uma ata de reunião. '
            f'Acesse o SIGOT para validar ou devolver para ajustes.',
        ),
    )


# ---------------------------------------------------------------
# Operações
# ---------------------------------------------------------------

def registrar_ata(tcc, dados):
    orientador = orientador_do_tcc(tcc)
    if orientador is None:
        raise ErroDeRegra(messages.M_SEM_ORIENTADOR, status_code=422)

    validar_data_reuniao(dados['dt_reuniao'], tcc.turma)

    with transaction.atomic():
        ata = AtaReuniao.objects.create(id_tcc=tcc, **dados)
        notificar_registro(ata, orientador)

    return ata


def atualizar_ata(ata, dados):
    """Ajuste pelo aluno. FE02 / RN02: ata validada é imutável (403 + MSG05)."""
    if ata.status_ata == 'VALIDADA':
        raise PermissionDenied(messages.ATA_MSG05)

    validar_data_reuniao(dados['dt_reuniao'], ata.id_tcc.turma)

    orientador = orientador_do_tcc(ata.id_tcc)

    with transaction.atomic():
        for campo, valor in dados.items():
            setattr(ata, campo, valor)
        # Volta para a fila de validação do orientador.
        ata.status_ata = 'PENDENTE_VALIDACAO'
        ata.txt_obs_devolucao = ''
        ata.save()

        if orientador:
            notificar_registro(ata, orientador)

    return ata


def validar_ata(ata):
    """FA01 A1.3."""
    if ata.status_ata != 'PENDENTE_VALIDACAO':
        raise ErroDeRegra(messages.M_ATA_NAO_PENDENTE, status_code=422)

    ata.status_ata = 'VALIDADA'
    ata.dt_validacao_orientador = timezone.now()
    ata.save(update_fields=['status_ata', 'dt_validacao_orientador'])
    return ata


def devolver_ata(ata, observacao):
    """FA01 A1.4: devolve e notifica o aluno."""
    if ata.status_ata != 'PENDENTE_VALIDACAO':
        raise ErroDeRegra(messages.M_ATA_NAO_PENDENTE, status_code=422)

    aluno = ata.id_tcc.aluno

    with transaction.atomic():
        ata.status_ata = 'DEVOLVIDA_AJUSTE'
        ata.txt_obs_devolucao = observacao
        ata.save(update_fields=['status_ata', 'txt_obs_devolucao'])

        enfileirar_email(
            aluno.email,
            'SIGOT: ata de orientação devolvida para ajustes',
            _corpo_ata(
                ata,
                _nome(aluno),
                f'Seu orientador devolveu a ata para ajustes.<br>'
                f'<strong>Observação:</strong> {escape(observacao)}',
            ),
        )

    return ata


# ---------------------------------------------------------------
# Monitor de assiduidade (FA02, query 8.2, RN03)
# ---------------------------------------------------------------

def classificar(dias_sem_reuniao):
    """RN03: semáforo verde / amarelo / vermelho."""
    if dias_sem_reuniao is None or dias_sem_reuniao > LIMITE_ATENCAO:
        return 'CRITICO', messages.FAIXA_CRITICO
    if dias_sem_reuniao > LIMITE_REGULAR:
        return 'ATENCAO', messages.FAIXA_ATENCAO
    return 'REGULAR', messages.FAIXA_REGULAR


def assiduidade_da_turma(turma):
    hoje = timezone.localdate()

    matriculas = (
        Matricula.objects
        .filter(id_turma=turma, status_matricula='ATIVA')
        .select_related('id_aluno', 'id_curso_origem_aluno')
        .annotate(
            total_atas=Count(
                'trabalhos__atas',
                filter=Q(trabalhos__ind_ativo=True),
                distinct=True,
            ),
            atas_validadas=Count(
                'trabalhos__atas',
                filter=Q(trabalhos__ind_ativo=True, trabalhos__atas__status_ata='VALIDADA'),
                distinct=True,
            ),
            ultima_reuniao=Max(
                'trabalhos__atas__dt_reuniao',
                filter=Q(trabalhos__ind_ativo=True),
            ),
        )
        .order_by('id_aluno__first_name', 'id_aluno__last_name')
    )

    linhas = []
    for m in matriculas:
        tcc = m.trabalhos.filter(ind_ativo=True).first()
        orientador = orientador_do_tcc(tcc) if tcc else None
        dias = (hoje - m.ultima_reuniao).days if m.ultima_reuniao else None
        faixa, rotulo = classificar(dias)

        linhas.append({
            'id_aluno': m.id_aluno_id,
            'nome_aluno': _nome(m.id_aluno),
            'email_aluno': m.id_aluno.email,
            'curso_origem': m.id_curso_origem_aluno.sigla,
            'id_tcc': tcc.pk if tcc else None,
            'titulo_tcc': tcc.txt_titulo if tcc else None,
            'nome_orientador': _nome(orientador) if orientador else None,
            'total_atas': m.total_atas,
            'atas_validadas': m.atas_validadas,
            'ultima_reuniao': m.ultima_reuniao,
            'dias_sem_reuniao': dias,
            'faixa': faixa,
            'rotulo_faixa': rotulo,
        })

    return linhas
