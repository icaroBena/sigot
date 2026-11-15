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