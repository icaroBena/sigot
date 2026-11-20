
from django.conf import settings
from django.core.mail import send_mail
from django.utils.html import strip_tags

from .models import FilaEmail


MAX_TENTATIVAS = 3


def enfileirar_email(destinatario, assunto, corpo_html):
    return FilaEmail.objects.create(
        destinatario=destinatario,
        assunto=assunto,
        corpo_html=corpo_html,
    )


def enviar_pendentes():
    enviados = 0

    pendentes = FilaEmail.objects.filter(
        status_envio='PENDENTE'
    ).order_by('dt_criacao')

    for item in pendentes:
        item.tentativas += 1

        try:
            resultado = send_mail(
                subject=item.assunto,
                message=strip_tags(item.corpo_html),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[item.destinatario],
                html_message=item.corpo_html,
            )

            if resultado:
                item.status_envio = 'ENVIADO'
                enviados += 1
            elif item.tentativas >= MAX_TENTATIVAS:
                item.status_envio = 'FALHA'

        except Exception:
            if item.tentativas >= MAX_TENTATIVAS:
                item.status_envio = 'FALHA'

        item.save()

    return enviados
