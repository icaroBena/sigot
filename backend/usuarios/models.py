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

    class Meta:
        db_table = 'tb_perfil_docente'

    def __str__(self):
        return f'Perfil de {self.id_docente}'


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