
from django.db import models


class ModeloBase(models.Model):
    ind_ativo = models.BooleanField(default=True)
    ts_modificacao = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Curso(ModeloBase):
    sigla = models.CharField(max_length=5, unique=True)
    nome = models.CharField(max_length=100)

    class Meta:
        db_table = 'tb_curso'
        ordering = ['nome']

    def __str__(self):
        return f'{self.sigla} - {self.nome}'
