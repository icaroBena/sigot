
from django.urls import path

from .views import (
    CadastroAlunoView,
    MeView,
    CursoListView,
    DocenteListView,
    AlunoBuscaView,
    PerfilDocenteView,
    LattesPreviaView,
    LattesConfirmarView,
    PerfilAcademicoPublicoView,
)
from tccs.views import OrientadoresAtivosView, MatchPainelView

urlpatterns = [
    path('docentes/perfil/', PerfilDocenteView.as_view(), name='docente-perfil'),
    path('docentes/perfil/lattes/previa/', LattesPreviaView.as_view(), name='docente-lattes-previa'),
    path('docentes/perfil/lattes/confirmar/', LattesConfirmarView.as_view(), name='docente-lattes-confirmar'),
    path('docentes/<int:pk>/perfil-academico/', PerfilAcademicoPublicoView.as_view(), name='docente-perfil-academico'),
    path('match/painel/', MatchPainelView.as_view(), name='match-painel'),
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
