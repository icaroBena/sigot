from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import ModeloBase
from turmas.models import Matricula


class TrabalhoTcc(ModeloBase):
    """UC_003 - Manter Proposta de TCC (tb_trabalho_tcc).

    O orientador NÃO é coluna desta tabela (decisão de escopo 5):
    ele fica só em tb_vinculo_orientacao (UC_004).
    O nível (TCC1/TCC2) é herdado da turma da matrícula (RN01).
    """

    MODALIDADES = [
        ('MONOGRAFIA', 'Monografia'),
        ('ARTIGO', 'Artigo'),
    ]

    SITUACOES_ARTIGO = [
        ('A_SUBMETER', 'Artigo a submeter'),
        ('PUBLICADO', 'Artigo publicado'),
    ]

    id_matricula = models.ForeignKey(
        Matricula,
        on_delete=models.PROTECT,
        related_name='trabalhos',
    )
    txt_titulo = models.CharField(max_length=200)
    txt_subtitulo = models.CharField(max_length=200, blank=True)
    txt_area_interesse = models.CharField(max_length=200)
    tp_modalidade = models.CharField(max_length=15, choices=MODALIDADES)
    st_artigo = models.CharField(
        max_length=15,
        choices=SITUACOES_ARTIGO,
        blank=True,
    )
    txt_obs_artigo = models.CharField(max_length=500, blank=True)
    url_link_artigo = models.CharField(max_length=255, blank=True)
    cod_doi = models.CharField(max_length=100, blank=True)
    txt_resumo = models.CharField(max_length=1500, blank=True)

    class Meta:
        db_table = 'tb_trabalho_tcc'
        ordering = ['-ts_modificacao']
        constraints = [
            # Objeto único: um trabalho ativo por matrícula.
            models.UniqueConstraint(
                fields=['id_matricula'],
                condition=models.Q(ind_ativo=True),
                name='uq_tcc_ativo_por_matricula',
            )
        ]

    def __str__(self):
        return self.txt_titulo

    @property
    def turma(self):
        return self.id_matricula.id_turma

    @property
    def aluno(self):
        return self.id_matricula.id_aluno

    def vinculo_ativo(self, tp_vinculo):
        return self.vinculos.filter(
            tp_vinculo=tp_vinculo,
            status_vinculo='ATIVO',
        ).select_related('id_docente').first()


class VinculoOrientacao(models.Model):
    """UC_004 - Vincular Orientador e Validar Carga Docente."""

    TIPOS = [
        ('ORIENTADOR', 'Orientador'),
        ('COORIENTADOR', 'Coorientador'),
    ]

    STATUS = [
        ('ATIVO', 'Ativo'),
        ('SUBSTITUIDO', 'Substituído'),
        ('ENCERRADO', 'Encerrado'),
    ]

    id_tcc = models.ForeignKey(
        TrabalhoTcc,
        on_delete=models.PROTECT,
        related_name='vinculos',
    )
    id_docente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='vinculos_orientacao',
    )
    tp_vinculo = models.CharField(max_length=15, choices=TIPOS)
    status_vinculo = models.CharField(
        max_length=15,
        choices=STATUS,
        default='ATIVO',
    )
    ind_alerta_sobrecarga = models.BooleanField(default=False)
    txt_motivo_troca = models.CharField(max_length=250, blank=True)
    dt_vinculacao = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'tb_vinculo_orientacao'
        ordering = ['-dt_vinculacao']
        constraints = [
            # Um orientador ativo e um coorientador ativo por trabalho.
            models.UniqueConstraint(
                fields=['id_tcc', 'tp_vinculo'],
                condition=models.Q(status_vinculo='ATIVO'),
                name='uq_vinculo_ativo_por_tipo',
            )
        ]

    def __str__(self):
        return f'{self.tp_vinculo}: {self.id_docente} -> {self.id_tcc}'
