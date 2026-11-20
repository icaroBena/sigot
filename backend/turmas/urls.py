
from django.urls import path

from .views import (
    TurmaListCreateView,
    TurmaDetailView,
    TurmaInativarView,
    EntrarTurmaView,
    MatriculasTurmaView,
    RemoverMatriculaView,
)

urlpatterns = [

path(
    '<int:pk>/matriculas/<int:id_aluno>/remover/',
    RemoverMatriculaView.as_view(),
    name='remover-matricula',
),
    path(
        '',
        TurmaListCreateView.as_view(),
        name='turma-list-create',
    ),
    path(
        '<int:pk>/',
        TurmaDetailView.as_view(),
        name='turma-detail',
    ),
    path(
        '<int:pk>/inativar/',
        TurmaInativarView.as_view(),
        name='turma-inativar',
    ),
    path(
        '<int:pk>/matriculas/',
        MatriculasTurmaView.as_view(),
        name='turma-matriculas',
    ),
    path(
        'entrar/',
        EntrarTurmaView.as_view(),
        name='turma-entrar',
    ),
]
