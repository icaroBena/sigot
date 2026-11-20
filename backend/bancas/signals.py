"""UC_008: banca CANCELADA -> remove os eventos das agendas Google.

O UC_008 não tem tela de cancelamento; hoje o status muda pelo admin (ou por
fluxos futuros). O sinal cobre qualquer origem sem criar fluxo novo.
"""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from core.emails import cancelar_pendentes

from .models import BancaDefesa


@receiver(pre_save, sender=BancaDefesa)
def guardar_status_anterior(sender, instance, **kwargs):
    instance._status_anterior = (
        BancaDefesa.objects.filter(pk=instance.pk).values_list('status_banca', flat=True).first()
        if instance.pk else None
    )


@receiver(post_save, sender=BancaDefesa)
def banca_cancelada(sender, instance, created, **kwargs):
    if created or instance.status_banca != 'CANCELADA':
        return
    if getattr(instance, '_status_anterior', None) == 'CANCELADA':
        return

    from .services import agendar_sincronizacao_google, chave_lembrete

    cancelar_pendentes(chave_lembrete(instance))  # não manda lembrete de banca cancelada
    agendar_sincronizacao_google(instance, cancelar=True)
