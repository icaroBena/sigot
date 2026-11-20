"""Regras de negócio do UC_008 (agendamento de bancas)."""

from datetime import datetime, timedelta, timezone as dt_timezone
from urllib.parse import urlencode

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.html import escape
from rest_framework.exceptions import PermissionDenied

from avaliacao.services import instrumento_vigente
from core.emails import cancelar_pendentes, enfileirar_email
from core.exceptions import ErroDeRegra
from tccs.services import docente_apto

from . import messages
from .models import BancaDefesa, MembroBanca


DIAS_ANTECEDENCIA_TCC2 = 15  # RN02


# ---------------------------------------------------------------
# Validações (RN01, RN02, RN03)
# ---------------------------------------------------------------

def exigir_professor_da_turma(usuario, tcc):
    if tcc.turma.id_docente_resp_id != usuario.id:
        raise PermissionDenied(messages.M_SOMENTE_PROFESSOR)


def validar_prazo(tcc, dt_defesa, hr_inicio, hr_fim, novo=True):
    if hr_fim <= hr_inicio:
        raise ErroDeRegra(messages.M_HORARIO_INVALIDO, status_code=422, campo='hr_fim')

    if novo and dt_defesa < timezone.localdate():
        raise ErroDeRegra(messages.M_DATA_PASSADA, status_code=422, campo='dt_defesa')

    turma = tcc.turma
    limite = turma.dt_limite_notas
    if limite is None:
        raise ErroDeRegra(messages.M_SEM_DT_LIMITE, status_code=422)

    if turma.ind_nivel_tcc == 'TCC2':
        # RN02 / FE01: no mínimo 15 dias antes do fechamento de notas.
        if dt_defesa > limite - timedelta(days=DIAS_ANTECEDENCIA_TCC2):
            raise ErroDeRegra(messages.BANCA_MSG03, status_code=422, campo='dt_defesa')
    elif dt_defesa > limite:
        # RN01: TCC1 até a data final de lançamento de notas.
        raise ErroDeRegra(
            messages.M_TCC1_APOS_LIMITE.format(DATA=limite.strftime('%d/%m/%Y')),
            status_code=422,
            campo='dt_defesa',
        )


def validar_conflitos(membros, dt_defesa, hr_inicio, hr_fim, ignorar_banca=None):
    """RN03 / FE02: ninguém em duas bancas com horários sobrepostos no mesmo dia."""
    ocupados = (
        MembroBanca.objects
        .filter(
            id_banca__status_banca__in=['AGENDADA', 'EM_ANDAMENTO'],
            id_banca__dt_defesa=dt_defesa,
            id_banca__hr_inicio__lt=hr_fim,
            id_banca__hr_fim__gt=hr_inicio,
        )
        .select_related('id_docente_interno', 'id_avaliador_externo')
    )
    if ignorar_banca is not None:
        ocupados = ocupados.exclude(id_banca=ignorar_banca)

    internos = {m['docente'].pk for m in membros if m.get('docente')}
    externos = {m['externo'].pk for m in membros if m.get('externo')}

    for ocupado in ocupados:
        if ocupado.id_docente_interno_id in internos or ocupado.id_avaliador_externo_id in externos:
            raise ErroDeRegra(
                messages.BANCA_MSG04.format(NOME_DOCENTE=ocupado.nome),
                status_code=409,
            )


# ---------------------------------------------------------------
# Calendário (.ics RFC 5545 + link do Google Agenda)
# ---------------------------------------------------------------

def inicio_e_fim(banca):
    tz = timezone.get_current_timezone()
    inicio = timezone.make_aware(datetime.combine(banca.dt_defesa, banca.hr_inicio), tz)
    fim = timezone.make_aware(datetime.combine(banca.dt_defesa, banca.hr_fim), tz)
    return inicio, fim


def _utc(momento):
    return momento.astimezone(dt_timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def _escapar_ics(texto):
    return (
        str(texto)
        .replace('\\', '\\\\')
        .replace(';', '\\;')
        .replace(',', '\\,')
        .replace('\n', '\\n')
    )


def titulo_evento(banca):
    tcc = banca.id_tcc
    return f'Defesa de {tcc.turma.ind_nivel_tcc}: {tcc.txt_titulo}'


def descricao_evento(banca):
    tcc = banca.id_tcc
    membros = ', '.join(m.nome for m in banca.membros.all())
    return (
        f'Discente: {tcc.aluno.get_full_name() or tcc.aluno.email}\n'
        f'Banca: {membros}\n'
        f'SIGOT: {settings.FRONTEND_URL.rstrip("/")}/bancas'
    )


def gerar_ics(banca, cancelar=False):
    inicio, fim = inicio_e_fim(banca)
    linhas = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//UEA EST//SIGOT//PT-BR',
        'CALSCALE:GREGORIAN',
        f'METHOD:{"CANCEL" if cancelar else "REQUEST"}',
        'BEGIN:VEVENT',
        f'UID:sigot-banca-{banca.pk}@uea.edu.br',
        f'SEQUENCE:{banca.nr_sequencia_ics}',
        f'DTSTAMP:{_utc(timezone.now())}',
        f'DTSTART:{_utc(inicio)}',
        f'DTEND:{_utc(fim)}',
        f'SUMMARY:{_escapar_ics(titulo_evento(banca))}',
        f'DESCRIPTION:{_escapar_ics(descricao_evento(banca))}',
        f'LOCATION:{_escapar_ics(banca.txt_local_link)}',
        f'STATUS:{"CANCELLED" if cancelar else "CONFIRMED"}',
        'END:VEVENT',
        'END:VCALENDAR',
    ]
    return '\r\n'.join(linhas) + '\r\n'


def link_google_agenda(banca):
    inicio, fim = inicio_e_fim(banca)
    parametros = urlencode({
        'action': 'TEMPLATE',
        'text': titulo_evento(banca),
        'dates': f'{_utc(inicio)}/{_utc(fim)}',
        'details': descricao_evento(banca),
        'location': banca.txt_local_link,
    })
    return f'https://calendar.google.com/calendar/render?{parametros}'


# ---------------------------------------------------------------
# Notificações (P9 / RN05 / FA02)
# ---------------------------------------------------------------

def participantes(banca):
    """Aluno + membros (orientador incluído), sem e-mails repetidos."""
    vistos = {}
    aluno = banca.id_tcc.aluno
    vistos[aluno.email] = aluno.get_full_name() or aluno.email
    for membro in banca.membros.select_related('id_docente_interno', 'id_avaliador_externo'):
        vistos.setdefault(membro.email, membro.nome)
    return vistos


def _corpo(banca, nome, introducao):
    inicio, _ = inicio_e_fim(banca)
    membros = ''.join(
        f'<li>{escape(m.nome)} — {escape(m.get_tp_papel_banca_display())}</li>'
        for m in banca.membros.all()
    )
    return (
        f'<p>Olá, {escape(nome)}.</p>'
        f'<p>{introducao}</p>'
        f'<ul>'
        f'<li><strong>Trabalho:</strong> {escape(banca.id_tcc.txt_titulo)}</li>'
        f'<li><strong>Data:</strong> {banca.dt_defesa:%d/%m/%Y}, '
        f'das {banca.hr_inicio:%H:%M} às {banca.hr_fim:%H:%M}</li>'
        f'<li><strong>Local:</strong> {escape(banca.txt_local_link)}</li>'
        f'</ul>'
        f'<p><strong>Banca:</strong></p><ul>{membros}</ul>'
        f'<p><a href="{escape(link_google_agenda(banca))}">Adicionar ao Google Agenda</a> '
        f'(o convite .ics segue em anexo).</p>'
    )


def chave_lembrete(banca):
    return f'BANCA_LEMBRETE:{banca.pk}'


def _links_planilha(banca):
    """UC_009 P1: link seguro e individual da planilha para cada examinador."""
    from .defesa import link_planilha

    return {m.email: link_planilha(m) for m in banca.membros.select_related('id_docente_interno', 'id_avaliador_externo')}


def notificar(banca, assunto, introducao):
    ics = gerar_ics(banca)
    links = _links_planilha(banca)
    for email, nome in participantes(banca).items():
        corpo = _corpo(banca, nome, introducao)
        if email in links:
            corpo += (
                f'<p><strong>Planilha Digital de Avaliação</strong> (disponível no dia da defesa; '
                f'link pessoal, não compartilhe): <a href="{escape(links[email])}">{escape(links[email])}</a></p>'
            )
        enfileirar_email(email, assunto, corpo, anexo_ics=ics)


def programar_lembrete(banca):
    """RN05: lembrete automático 24h antes (cancela o anterior, se houver)."""
    cancelar_pendentes(chave_lembrete(banca))

    inicio, _ = inicio_e_fim(banca)
    envio = max(inicio - timedelta(hours=24), timezone.now())

    for email, nome in participantes(banca).items():
        enfileirar_email(
            email,
            'SIGOT: lembrete — defesa de TCC em 24 horas',
            _corpo(banca, nome, 'Lembrete: a defesa de TCC acontece em aproximadamente 24 horas.'),
            dt_agendamento=envio,
            chave_referencia=chave_lembrete(banca),
        )


# ---------------------------------------------------------------
# Operações
# ---------------------------------------------------------------

def montar_membros(tcc, docentes_internos, externos):
    """Orientador entra automaticamente; examinadores internos precisam de Lattes."""
    vinculo = tcc.vinculo_ativo('ORIENTADOR')
    if vinculo is None:
        raise ErroDeRegra(messages.M_SEM_ORIENTADOR, status_code=422)

    orientador = vinculo.id_docente

    if not docentes_internos and not externos:
        raise ErroDeRegra(messages.M_SEM_EXAMINADOR, status_code=422, campo='membros')

    membros = [{'docente': orientador, 'papel': 'ORIENTADOR'}]
    for docente in docentes_internos:
        if docente.pk == orientador.pk:
            raise ErroDeRegra(messages.M_ORIENTADOR_COMO_EXAMINADOR, status_code=422, campo='membros')
        if not docente_apto(docente):  # decisão de escopo 4
            raise ErroDeRegra(
                messages.M_MEMBRO_INAPTO.format(NOME_DOCENTE=docente.get_full_name() or docente.email),
                status_code=422,
                campo='membros',
            )
        membros.append({'docente': docente, 'papel': 'EXAMINADOR_INTERNO'})

    for externo in externos:
        membros.append({'externo': externo, 'papel': 'EXAMINADOR_EXTERNO'})

    return membros


def agendar_banca(tcc, dados, docentes_internos, externos):
    if tcc.bancas.filter(status_banca__in=['AGENDADA', 'EM_ANDAMENTO', 'CONCLUIDA']).exists():
        raise ErroDeRegra(messages.M_BANCA_JA_AGENDADA, status_code=409)

    turma = tcc.turma
    instrumento = instrumento_vigente(turma.ind_nivel_tcc, tcc.tp_modalidade)
    if instrumento is None:
        raise ErroDeRegra(
            messages.M_SEM_INSTRUMENTO.format(
                NIVEL=turma.ind_nivel_tcc,
                MODALIDADE=tcc.get_tp_modalidade_display(),
            ),
            status_code=422,
        )

    membros = montar_membros(tcc, docentes_internos, externos)
    validar_prazo(tcc, dados['dt_defesa'], dados['hr_inicio'], dados['hr_fim'])
    validar_conflitos(membros, dados['dt_defesa'], dados['hr_inicio'], dados['hr_fim'])

    with transaction.atomic():
        banca = BancaDefesa.objects.create(id_tcc=tcc, id_instrumento_aval=instrumento, **dados)
        MembroBanca.objects.bulk_create([
            MembroBanca(
                id_banca=banca,
                id_docente_interno=m.get('docente'),
                id_avaliador_externo=m.get('externo'),
                tp_papel_banca=m['papel'],
            )
            for m in membros
        ])
        notificar(
            banca,
            'SIGOT: convite para banca de defesa de TCC',
            'Você foi convocado(a) para a sessão pública de defesa de TCC abaixo.',
        )
        programar_lembrete(banca)
        agendar_sincronizacao_google(banca)

    return banca


def agendar_sincronizacao_google(banca, cancelar=False):
    """Google Calendar só depois do commit: falha no Google não desfaz nada."""
    from .google_calendar import sincronizar_banca

    transaction.on_commit(lambda: sincronizar_banca(banca, cancelar=cancelar))


def reagendar_banca(banca, dados):
    """FA02: revalida RN01/RN02/RN03, reenvia .ics e reprograma o lembrete."""
    if banca.status_banca != 'AGENDADA':
        raise ErroDeRegra(messages.M_BANCA_NAO_AGENDADA, status_code=422)

    validar_prazo(banca.id_tcc, dados['dt_defesa'], dados['hr_inicio'], dados['hr_fim'])

    membros = [
        {'docente': m.id_docente_interno} if m.id_docente_interno_id else {'externo': m.id_avaliador_externo}
        for m in banca.membros.select_related('id_docente_interno', 'id_avaliador_externo')
    ]
    validar_conflitos(membros, dados['dt_defesa'], dados['hr_inicio'], dados['hr_fim'], ignorar_banca=banca)

    with transaction.atomic():
        for campo, valor in dados.items():
            setattr(banca, campo, valor)
        banca.nr_sequencia_ics += 1
        banca.save()

        notificar(
            banca,
            'SIGOT: banca de defesa de TCC reagendada',
            'O agendamento da banca de defesa foi atualizado. Confira os novos dados.',
        )
        programar_lembrete(banca)
        agendar_sincronizacao_google(banca)

    return banca


def tcc_tem_banca_agendada(tcc):
    return tcc.bancas.filter(status_banca='AGENDADA').exists()
