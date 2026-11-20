from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    email = models.EmailField(unique=True)
    matricula = models.CharField(max_length=20, blank=True)
    id_curso_origem = models.ForeignKey(
        'core.Curso', null=True, blank=True, on_delete=models.PROTECT
    )

    class Meta:
        db_table = 'tb_usuario'


class PerfilDocente(models.Model):
    """UC_005 (P1-P6): perfil acadêmico do docente.

    Decisão de escopo 4: o Lattes é obrigatório e digitado manualmente,
    gravado como https://lattes.cnpq.br/ID16. Sem Lattes o docente não
    pode ser orientador nem membro de banca.
    """

    id_docente = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='perfil_docente',
    )
    titulacao = models.CharField(max_length=30, blank=True)
    url_lattes = models.CharField(max_length=255, blank=True)
    txt_linhas_pesquisa = models.CharField(max_length=500, blank=True)
    dt_atualizacao = models.DateTimeField(auto_now=True)

    # UC_005 P4: resumo importado do XML do Lattes (formação, artigos,
    # projetos, palavras-chave). Áreas, linhas, titulação e link continuam
    # nos campos acima — não há duplicação.
    dados_lattes = models.JSONField(default=dict, blank=True)
    dt_importacao_lattes = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'tb_perfil_docente'

    def __str__(self):
        return f'Perfil de {self.id_docente}'


class IntegracaoGoogle(models.Model):
    """UC_008: conta Google conectada por OAuth 2.0 (escopo calendar.events).

    Tokens sempre CIFRADOS (core.cripto). Nenhuma senha do Google é guardada.
    """

    id_usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name='integracao_google',
    )
    refresh_token_cifrado = models.TextField()
    access_token_cifrado = models.TextField(blank=True)
    dt_expiracao_access = models.DateTimeField(null=True, blank=True)
    txt_escopos = models.CharField(max_length=500)
    dt_conexao = models.DateTimeField(auto_now_add=True)
    ind_ativa = models.BooleanField(default=True)
    txt_ultimo_erro = models.CharField(max_length=300, blank=True)

    class Meta:
        db_table = 'tb_integracao_google'

    def __str__(self):
        return f'Google de {self.id_usuario}'


class DocenteAreaInteresse(models.Model):
    """UC_005: tags de áreas de interesse do docente (usadas no Match)."""

    id_docente = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='areas_interesse',
    )
    nom_area_tag = models.CharField(max_length=80)

    class Meta:
        db_table = 'tb_docente_area_interesse'
        ordering = ['nom_area_tag']
        constraints = [
            models.UniqueConstraint(
                fields=['id_docente', 'nom_area_tag'],
                name='uq_docente_area_tag',
            )
        ]

    def __str__(self):
        return self.nom_area_tag