
from django.urls import path

from .views import (
    CadastroAlunoView,
    MeView,
    CursoListView,
    DocenteListView,
    AlunoBuscaView,
    PerfilDocenteView,
)
from tccs.views import OrientadoresAtivosView

urlpatterns = [
    path('docentes/perfil/', PerfilDocenteView.as_view(), name='docente-perfil'),
    path(
        'docentes/orientadores-ativos/',
        OrientadoresAtivosView.as_view(),
        name='docentes-orientadores-ativos',
    ),
    path('usuarios/alunos/', AlunoBuscaView.as_view(), name='aluno-busca',),
    path('auth/cadastro/', CadastroAlunoView.as_view()),
    path('auth/me/', MeView.as_view()),
    path('cursos/', CursoListView.as_view()),
    path('docentes/', DocenteListView.as_view(), name='docentes-list'),
]
