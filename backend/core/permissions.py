
from rest_framework.permissions import BasePermission


PERFIS_DOCENTES = [
    'ORIENTADOR',
    'PROFESSOR_DISCIPLINA',
    'COORDENADOR_CURSO',
]


def tem_perfil(*perfis):
    class TemPerfil(BasePermission):
        message = 'Você não tem permissão para acessar este recurso.'

        def has_permission(self, request, view):
            usuario = request.user

            return bool(
                usuario
                and usuario.is_authenticated
                and usuario.groups.filter(name__in=perfis).exists()
            )

    return TemPerfil
