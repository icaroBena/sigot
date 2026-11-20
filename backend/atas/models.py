from django.db import models

from tccs.models import TrabalhoTcc


class AtaReuniao(models.Model):
    """UC_006 - Gerenciar Atas de Orientação e Assiduidade (tb_ata_reuniao)."""

    STATUS = [
        ('PENDENTE_VALIDACAO', 'Pendente de validação'),
        ('VALIDADA', 'Validada'),
        ('DEVOLVIDA_AJUSTE', 'Devolvida para ajuste'),
    ]

    id_tcc = models.ForeignKey(
        TrabalhoTcc,
        on_delete=models.PROTECT,
        related_name='atas',
    )
    dt_reuniao = models.DateField()
    txt_pauta_resumo = models.CharField(max_length=2000)
    txt_proximos_passos = models.CharField(max_length=1000)
    status_ata = models.CharField(
        max_length=25,
        choices=STATUS,
        default='PENDENTE_VALIDACAO',
    )
    txt_obs_devolucao = models.CharField(max_length=500, blank=True)
    ts_registro = models.DateTimeField(auto_now_add=True)
    dt_validacao_orientador = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'tb_ata_reuniao'
        ordering = ['-dt_reuniao', '-ts_registro']

    def __str__(self):
        return f'Ata {self.dt_reuniao:%d/%m/%Y} - {self.id_tcc}'
