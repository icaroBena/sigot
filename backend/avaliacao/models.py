from django.db import models

from core.models import ModeloBase


class InstrumentoAvaliacao(ModeloBase):
    """UC_007 - Instrumento/planilha de avaliação (tb_instrumento_aval)."""

    NIVEIS = [
        ('TCC1', 'TCC1'),
        ('TCC2', 'TCC2'),
        ('AMBOS', 'Ambos'),
    ]

    MODALIDADES = [
        ('MONOGRAFIA', 'Monografia'),
        ('ARTIGO', 'Artigo'),
        ('AMBAS', 'Ambas'),
    ]

    nom_instrumento = models.CharField(max_length=100)
    ind_nivel_tcc = models.CharField(max_length=5, choices=NIVEIS)
    tp_modalidade = models.CharField(max_length=15, choices=MODALIDADES)
    ind_vigente = models.BooleanField(default=False)

    # RN02: versionamento (a versão nova aponta para a anterior).
    nr_versao = models.PositiveSmallIntegerField(default=1)
    id_instrumento_origem = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='versoes',
    )

    class Meta:
        db_table = 'tb_instrumento_aval'
        ordering = ['-ind_vigente', 'ind_nivel_tcc', 'tp_modalidade', '-nr_versao']

    def __str__(self):
        return f'{self.nom_instrumento} (v{self.nr_versao})'


class CriterioRubrica(models.Model):
    """UC_007 - Critério da rubrica (tb_criterio_rubrica)."""

    id_instrumento = models.ForeignKey(
        InstrumentoAvaliacao,
        on_delete=models.CASCADE,
        related_name='criterios',
    )
    nom_criterio = models.CharField(max_length=100)
    des_criterio = models.CharField(max_length=300)
    vl_peso = models.DecimalField(max_digits=5, decimal_places=2)
    vl_nota_max = models.DecimalField(max_digits=4, decimal_places=2)
    nr_ordem = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = 'tb_criterio_rubrica'
        ordering = ['nr_ordem', 'id']

    def __str__(self):
        return self.nom_criterio
