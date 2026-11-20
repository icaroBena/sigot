
import secrets

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from core.models import Curso, ModeloBase


ALFABETO = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'


def gerar_codigo_acesso():
    def bloco():
        return ''.join(secrets.choice(ALFABETO) for _ in range(4))

    return f'{bloco()}-{bloco()}'


class Turma(ModeloBase):
    NIVEIS = [
        ('TCC1', 'TCC1'),
        ('TCC2', 'TCC2'),
    ]

    PERIODOS = [
        (1, '1º Semestre'),
        (2, '2º Semestre'),
    ]

    ano_letivo = models.PositiveSmallIntegerField()

    periodo_letivo = models.PositiveSmallIntegerField(
        choices=PERIODOS
    )

    cod_turma = models.CharField(
        max_length=20,
    )

    id_curso = models.ForeignKey(
        Curso,
        on_delete=models.PROTECT,
        related_name='turmas'
    )

    id_docente_resp = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='turmas_responsavel',
    )

    ind_nivel_tcc = models.CharField(
        max_length=4,
        choices=NIVEIS,
    )

    cod_acesso_classroom = models.CharField(
        max_length=9,
        unique=True,
        editable=False,
        blank=True
    )

    dt_limite_notas = models.DateField(
        null=True,
        blank=True
    )

    # UC_006 RN01: período letivo da turma. Opcionais para não quebrar
    # turmas antigas; quando preenchidos, limitam a data das atas.
    dt_inicio_letivo = models.DateField(null=True, blank=True)
    dt_fim_letivo = models.DateField(null=True, blank=True)

    class Meta:
        db_table = 'tb_turma'
        ordering = ['-ano_letivo', 'periodo_letivo', 'cod_turma']
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'cod_turma',
                    'ano_letivo',
                    'periodo_letivo'
                ],
                name='uq_turma_oferta'
            )
        ]

    def __str__(self):
        return (
            f'{self.cod_turma} '
            f'{self.ano_letivo}/{self.periodo_letivo}'
        )

    def clean(self):
        super().clean()

        if self.pk:
            nivel_anterior = (
                Turma.objects
                .filter(pk=self.pk)
                .values_list('ind_nivel_tcc', flat=True)
                .first()
            )

            if (
                nivel_anterior
                and nivel_anterior != self.ind_nivel_tcc
                and self.matriculas.filter(
                    status_matricula='ATIVA'
                ).exists()
            ):
                # Import local: messages não depende de models, mas evita ciclos futuros.
                from .messages import TURMA_M06

                raise ValidationError({'ind_nivel_tcc': TURMA_M06})

    def save(self, *args, **kwargs):
        if not self.cod_acesso_classroom:
            while True:
                codigo = gerar_codigo_acesso()

                if not Turma.objects.filter(
                    cod_acesso_classroom=codigo
                ).exists():
                    self.cod_acesso_classroom = codigo
                    break

        self.full_clean()
        super().save(*args, **kwargs)


class Matricula(models.Model):
    INGRESSOS = [
        ('CODIGO_ACESSO', 'Código de acesso'),
        ('INCLUSAO_DIRETA', 'Inclusão direta'),
    ]

    STATUS = [
        ('ATIVA', 'Ativa'),
        ('REMOVIDA', 'Removida'),
    ]

    id_turma = models.ForeignKey(
        Turma,
        on_delete=models.PROTECT,
        related_name='matriculas'
    )

    id_aluno = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='matriculas'
    )

    id_curso_origem_aluno = models.ForeignKey(
        Curso,
        on_delete=models.PROTECT,
        related_name='+'
    )

    tp_ingresso = models.CharField(
        max_length=20,
        choices=INGRESSOS
    )

    status_matricula = models.CharField(
        max_length=15,
        choices=STATUS,
        default='ATIVA'
    )

    txt_justificativa_remocao = models.CharField(
        max_length=300,
        blank=True
    )

    dt_matricula = models.DateTimeField(
        default=timezone.now
    )

    class Meta:
        db_table = 'tb_matricula_turma'
        ordering = ['-dt_matricula']
        constraints = [
            models.UniqueConstraint(
                fields=['id_turma', 'id_aluno'],
                condition=models.Q(status_matricula='ATIVA'),
                name='uq_matricula_ativa',
            )
        ]

    def __str__(self):
        return f'{self.id_aluno} - {self.id_turma}'
