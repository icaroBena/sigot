import secrets

from django.conf import settings
from django.db import models

from avaliacao.models import InstrumentoAvaliacao
from tccs.models import TrabalhoTcc


def gerar_token():
    """P8: token individual seguro de acesso à planilha de avaliação (UC_009)."""
    return secrets.token_urlsafe(32)


class AvaliadorExterno(models.Model):
    """UC_008 FA01 (tb_avaliador_externo)."""

    TITULACOES = [
        ('ESPECIALISTA', 'Especialista'),
        ('MESTRE', 'Mestre'),
        ('DOUTOR', 'Doutor'),
    ]

    nom_completo = models.CharField(max_length=120)
    email_externo = models.EmailField(max_length=120, unique=True)
    titulacao = models.CharField(max_length=30, choices=TITULACOES)
    instituicao_origem = models.CharField(max_length=100)

    class Meta:
        db_table = 'tb_avaliador_externo'
        ordering = ['nom_completo']

    def __str__(self):
        return f'{self.nom_completo} ({self.instituicao_origem})'


class BancaDefesa(models.Model):
    """UC_008 / UC_009 (tb_banca_defesa)."""

    STATUS = [
        ('AGENDADA', 'Agendada'),
        ('EM_ANDAMENTO', 'Em andamento'),   # UC_009: primeira nota lançada
        ('CONCLUIDA', 'Concluída'),         # UC_009: banca consolidada
        ('CANCELADA', 'Cancelada'),
    ]

    RESULTADOS = [
        ('APROVADO', 'Aprovado'),
        ('APROVADO_COM_RESSALVAS', 'Aprovado com ressalvas'),
        ('REPROVADO', 'Reprovado'),
    ]

    id_tcc = models.ForeignKey(TrabalhoTcc, on_delete=models.PROTECT, related_name='bancas')
    id_instrumento_aval = models.ForeignKey(
        InstrumentoAvaliacao,
        on_delete=models.PROTECT,
        related_name='bancas',
    )
    dt_defesa = models.DateField()
    hr_inicio = models.TimeField()
    hr_fim = models.TimeField()
    txt_local_link = models.CharField(max_length=200)
    status_banca = models.CharField(max_length=20, choices=STATUS, default='AGENDADA')
    vl_media_final = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    url_ata_pdf = models.CharField(max_length=255, blank=True)

    # UC_009 (consolidação)
    ind_resultado = models.CharField(max_length=25, choices=RESULTADOS, blank=True)
    txt_ressalvas = models.CharField(max_length=1000, blank=True)
    dt_consolidacao = models.DateTimeField(null=True, blank=True)

    # RFC 5545: o reagendamento reenvia o mesmo UID com SEQUENCE maior.
    nr_sequencia_ics = models.PositiveIntegerField(default=0)
    ts_registro = models.DateTimeField(auto_now_add=True)
    ts_modificacao = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tb_banca_defesa'
        ordering = ['dt_defesa', 'hr_inicio']

    def __str__(self):
        return f'Banca {self.dt_defesa:%d/%m/%Y} - {self.id_tcc}'


class EventoGoogleBanca(models.Model):
    """UC_008: evento criado na agenda Google de um participante (evita duplicar)."""

    STATUS = [
        ('SINCRONIZADO', 'Sincronizado'),
        ('CANCELADO', 'Cancelado'),
        ('ERRO', 'Erro'),
    ]

    id_banca = models.ForeignKey('BancaDefesa', on_delete=models.CASCADE, related_name='eventos_google')
    id_usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='eventos_google',
    )
    id_evento_google = models.CharField(max_length=1024)
    status_sync = models.CharField(max_length=15, choices=STATUS)
    txt_ultimo_erro = models.CharField(max_length=300, blank=True)
    ts_sincronizacao = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tb_evento_google_banca'
        constraints = [
            models.UniqueConstraint(fields=['id_banca', 'id_usuario'], name='uq_evento_google_banca_usuario'),
        ]


class MembroBanca(models.Model):
    """UC_008 (tb_membro_banca): interno (docente) OU externo."""

    PAPEIS = [
        ('ORIENTADOR', 'Orientador (presidente)'),
        ('EXAMINADOR_INTERNO', 'Examinador interno'),
        ('EXAMINADOR_EXTERNO', 'Examinador externo'),
    ]

    id_banca = models.ForeignKey(BancaDefesa, on_delete=models.CASCADE, related_name='membros')
    id_docente_interno = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='participacoes_banca',
    )
    id_avaliador_externo = models.ForeignKey(
        AvaliadorExterno,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name='participacoes_banca',
    )
    tp_papel_banca = models.CharField(max_length=20, choices=PAPEIS)
    vl_nota_individual = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    token_acesso = models.CharField(max_length=64, unique=True, default=gerar_token)

    # UC_009 (planilha digital)
    txt_parecer_avaliador = models.CharField(max_length=1000, blank=True)
    ind_submetido = models.BooleanField(default=False)
    dt_submissao = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'tb_membro_banca'
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(id_docente_interno__isnull=False, id_avaliador_externo__isnull=True)
                    | models.Q(id_docente_interno__isnull=True, id_avaliador_externo__isnull=False)
                ),
                name='ck_membro_interno_ou_externo',
            ),
        ]

    @property
    def nome(self):
        if self.id_docente_interno_id:
            d = self.id_docente_interno
            return d.get_full_name() or d.email
        return self.id_avaliador_externo.nom_completo

    @property
    def email(self):
        if self.id_docente_interno_id:
            return self.id_docente_interno.email
        return self.id_avaliador_externo.email_externo

    def __str__(self):
        return f'{self.get_tp_papel_banca_display()}: {self.nome}'


class NotaCriterioMembro(models.Model):
    """UC_009 (tb_nota_criterio_membro): nota de um examinador num critério."""

    id_membro_banca = models.ForeignKey(MembroBanca, on_delete=models.CASCADE, related_name='notas')
    id_criterio = models.ForeignKey(
        'avaliacao.CriterioRubrica',
        on_delete=models.PROTECT,  # critério com nota não pode sumir (UC_007 RN02)
        related_name='notas',
    )
    vl_nota_atribuida = models.DecimalField(max_digits=4, decimal_places=2)
    ts_autosave = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tb_nota_criterio_membro'
        constraints = [
            models.UniqueConstraint(fields=['id_membro_banca', 'id_criterio'], name='uq_nota_membro_criterio'),
        ]


class DocumentoEmitido(models.Model):
    """UC_009 (tb_documento_emitido): Ata e Declarações com autenticidade.

    cod_verificacao: impresso no PDF; permite consultar o documento.
    hash_sha256: hash do arquivo emitido; confere se o PDF foi alterado.
    """

    TIPOS = [
        ('ATA', 'Ata de Avaliação'),
        ('DECLARACAO', 'Declaração de Participação em Banca'),
        ('HISTORICO_BANCAS', 'Histórico de Participação em Bancas'),  # UC_010 R05 (RN03)
    ]

    tp_documento = models.CharField(max_length=20, choices=TIPOS)
    id_banca = models.ForeignKey(
        BancaDefesa, null=True, blank=True, on_delete=models.PROTECT, related_name='documentos',
    )
    id_membro_banca = models.ForeignKey(
        MembroBanca, null=True, blank=True, on_delete=models.PROTECT, related_name='documentos',
    )
    id_docente = models.ForeignKey(  # UC_010 R05: dono do histórico
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name='historicos_emitidos',
    )
    txt_resumo = models.CharField(max_length=300, blank=True)
    cod_verificacao = models.CharField(max_length=20, unique=True)
    hash_sha256 = models.CharField(max_length=64)
    arquivo = models.CharField(max_length=255)  # relativo a MEDIA_ROOT
    dt_emissao = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'tb_documento_emitido'
        ordering = ['-dt_emissao']


class TransicaoTcc1Tcc2(models.Model):
    """UC_009 FA01 (tb_transicao_tcc1_tcc2): avanço direto por artigo publicado."""

    STATUS = [
        ('PREALOCADO', 'Pré-alocado (aguardando turma de TCC2)'),
        ('MATRICULADO', 'Matriculado na turma de TCC2'),
    ]

    id_tcc_origem = models.OneToOneField(TrabalhoTcc, on_delete=models.PROTECT, related_name='transicao_tcc2')
    id_aluno = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='transicoes_tcc2')
    vl_nota_reproduzida = models.DecimalField(max_digits=4, decimal_places=2)
    ano_periodo_destino = models.CharField(max_length=10)  # ex.: 2027/1
    status_transicao = models.CharField(max_length=20, choices=STATUS)
    id_tcc_destino = models.ForeignKey(
        TrabalhoTcc, null=True, blank=True, on_delete=models.PROTECT, related_name='origem_transicao',
    )
    dt_encaminhamento = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'tb_transicao_tcc1_tcc2'
