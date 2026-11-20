
from pathlib import Path

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.db.models import Q
from django.utils import timezone
from django.utils.html import strip_tags

from .models import FilaEmail


MAX_TENTATIVAS = 3


def enfileirar_email(
    destinatario,
    assunto,
    corpo_html,
    anexo_ics='',
    dt_agendamento=None,
    chave_referencia='',
    anexo_arquivo='',
    anexo_nome='',
):
    """Sempre use esta função para enviar e-mails (CLAUDE.md).

    - anexo_ics: conteúdo iCalendar anexado como convite.ics (UC_008).
    - dt_agendamento: o e-mail só sai a partir desse momento (lembretes).
    - chave_referencia: permite cancelar depois (ex.: 'BANCA_LEMBRETE:12').
    - anexo_arquivo/anexo_nome: PDF em MEDIA_ROOT (UC_009: Ata e Declaração).
    """
    return FilaEmail.objects.create(
        destinatario=destinatario,
        assunto=assunto,
        corpo_html=corpo_html,
        anexo_ics=anexo_ics,
        dt_agendamento=dt_agendamento,
        chave_referencia=chave_referencia,
        anexo_arquivo=anexo_arquivo,
        anexo_nome=anexo_nome,
    )


def cancelar_pendentes(chave_referencia):
    """Cancela e-mails ainda não enviados com a chave (ex.: lembrete antigo)."""
    return FilaEmail.objects.filter(
        chave_referencia=chave_referencia,
        status_envio='PENDENTE',
    ).update(status_envio='CANCELADO')


def enviar_pendentes():
    enviados = 0

    pendentes = FilaEmail.objects.filter(
        Q(dt_agendamento__isnull=True) | Q(dt_agendamento__lte=timezone.now()),
        status_envio='PENDENTE',
    ).order_by('dt_criacao')

    for item in pendentes:
        item.tentativas += 1

        try:
            mensagem = EmailMultiAlternatives(
                subject=item.assunto,
                body=strip_tags(item.corpo_html),
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[item.destinatario],
            )
            mensagem.attach_alternative(item.corpo_html, 'text/html')

            if item.anexo_ics:
                mensagem.attach(
                    'convite.ics',
                    item.anexo_ics,
                    'text/calendar; charset=utf-8; method=REQUEST',
                )

            if item.anexo_arquivo:
                caminho = Path(settings.MEDIA_ROOT) / item.anexo_arquivo
                mensagem.attach(
                    item.anexo_nome or caminho.name,
                    caminho.read_bytes(),
                    'application/pdf',
                )

            if mensagem.send():
                item.status_envio = 'ENVIADO'
                enviados += 1
            elif item.tentativas >= MAX_TENTATIVAS:
                item.status_envio = 'FALHA'

        except Exception:
            if item.tentativas >= MAX_TENTATIVAS:
                item.status_envio = 'FALHA'

        item.save()

    return enviados
