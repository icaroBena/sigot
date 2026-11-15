
import secrets
import string

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

from core.models import Curso, ModeloBase
from usuarios.models import Usuario


def gerar_codigo_acesso():
    """Gera um código aleatório no formato XXXX-XXXX."""
    caracteres = string.ascii_uppercase + string.digits

    primeira_parte = ''.join(
        secrets.choice(caracteres) for _ in range(4)
    )
    segunda_parte = ''.join(
        secrets.choice(caracteres) for _ in range(4)
    )

    return f'{primeira_parte}-{segunda_parte}'


class Turma(ModeloBase):

    class Nivel(models.TextChoices):
        TCC1 = 'TCC1', 'TCC I'
        TCC2 = 'TCC2', 'TCC II'

    codigo_acesso = models.CharField(
        max_length=9,
        unique=True,
        editable=False,
        blank=True,
    )

    curso = models.ForeignKey(
        Curso,
        on_delete=models.PROTECT,
        related_name='turmas',
    )

    professor_disciplina = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='turmas_ministradas',
    )

    periodo_letivo = models.CharField(
        max_length=6,
        validators=[
            RegexValidator(
                regex=r'^\d{4}\.[12]$',
                message='Informe o período no formato AAAA.1 ou AAAA.2.',
            )
        ],
    )

    nivel = models.CharField(
        max_length=4,
        choices=Nivel.choices,
    )

    class Meta:
        db_table = 'tb_turma'
        ordering = ['-periodo_letivo', 'curso__nome']

    def __str__(self):
        return (
            f'{self.curso.sigla} - {self.get_nivel_display()} '
            f'({self.periodo_letivo})'
        )

    def clean(self):
        super().clean()

        if self.pk:
            nivel_anterior = (
                Turma.objects
                .filter(pk=self.pk)
                .values_list('nivel', flat=True)
                .first()
            )

            if (
                nivel_anterior
                and nivel_anterior != self.nivel
                and self.inscricoes.exists()
            ):
                raise ValidationError({
                    'nivel': (
                        'Não é possível alterar o nível da turma '
                        'porque já existem alunos vinculados.'
                    )
                })

    def save(self, *args, **kwargs):
        if not self.codigo_acesso:
            while True:
                codigo = gerar_codigo_acesso()

                if not Turma.objects.filter(
                    codigo_acesso=codigo
                ).exists():
                    self.codigo_acesso = codigo
                    break

        self.full_clean()
        super().save(*args, **kwargs)


class InscricaoTurma(models.Model):
    turma = models.ForeignKey(
        Turma,
        on_delete=models.PROTECT,
        related_name='inscricoes',
    )

    aluno = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='inscricoes_turma',
    )

    data_ingresso = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'tb_inscricao_turma'
        ordering = ['-data_ingresso']
        constraints = [
            models.UniqueConstraint(
                fields=['turma', 'aluno'],
                name='uq_aluno_turma',
            )
        ]

    def __str__(self):
        return f'{self.aluno} - {self.turma}'
