
from django.urls import path

from .views import (
    CadastroAlunoView,
    MeView,
    CursoListView,
    DocenteListView,
    AlunoBuscaView,
)
urlpatterns = [
    path('usuarios/alunos/', AlunoBuscaView.as_view(), name='aluno-busca',),
    path('auth/cadastro/', CadastroAlunoView.as_view()),
    path('auth/me/', MeView.as_view()),
    path('cursos/', CursoListView.as_view()),
    path('docentes/', DocenteListView.as_view(), name='docentes-list'),
]
