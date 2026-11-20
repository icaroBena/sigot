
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


class Auditoria(models.Model):
    id_usuario = models.PositiveIntegerField(null=True, blank=True)
    email_usuario = models.EmailField(blank=True)

    acao = models.CharField(max_length=20)
    entidade = models.CharField(max_length=50)
    id_registro = models.PositiveIntegerField()

    ts_operacao = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'tb_auditoria'
        ordering = ['-ts_operacao']

    def __str__(self):
        return f'{self.acao} - {self.entidade} ({self.id_registro})'

class FilaEmail(models.Model):
    destinatario = models.EmailField()
    assunto = models.CharField(max_length=200)
    corpo_html = models.TextField()
    status_envio = models.CharField(
        max_length=20,
        default='PENDENTE',
    )
    tentativas = models.PositiveSmallIntegerField(default=0)
    dt_criacao = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'tb_fila_email'

    def __str__(self):
        return f'{self.destinatario} - {self.status_envio}'


class ParametroSistema(models.Model):
    """Parâmetros configuráveis (ex.: LIMITE_IDEAL_ORIENTANDOS do UC_004)."""

    cod_parametro = models.CharField(max_length=50, unique=True)
    vlr_parametro = models.CharField(max_length=100)
    txt_descricao = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = 'tb_parametro_sistema'
        ordering = ['cod_parametro']

    def __str__(self):
        return f'{self.cod_parametro} = {self.vlr_parametro}'


def obter_parametro_int(cod_parametro, padrao):
    """Lê um parâmetro inteiro; se não existir ou for inválido, usa o padrão."""
    valor = (
        ParametroSistema.objects
        .filter(cod_parametro=cod_parametro)
        .values_list('vlr_parametro', flat=True)
        .first()
    )
    try:
        return int(valor)
    except (TypeError, ValueError):
        return padrao