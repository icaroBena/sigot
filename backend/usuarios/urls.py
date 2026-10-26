from django.urls import path

from .views import CadastroAlunoView, CursoListView, MeView

urlpatterns = [
    path('auth/cadastro/', CadastroAlunoView.as_view()),
    path('auth/me/', MeView.as_view()),
    path('cursos/', CursoListView.as_view()),
]