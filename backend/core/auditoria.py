
from .models import Auditoria


def registrar(usuario, acao, entidade, id_registro):
    Auditoria.objects.create(
        id_usuario=usuario.id if usuario else None,
        email_usuario=usuario.email if usuario else '',
        acao=acao,
        entidade=entidade,
        id_registro=id_registro,
    )
