
from django.urls import path

from .views import (
    TurmaListCreateView,
    TurmaDetailView,
    TurmaInativarView,
    EntrarTurmaView,
)

urlpatterns = [
    path('', TurmaListCreateView.as_view(), name='turma-list-create'),
    path('<int:pk>/', TurmaDetailView.as_view(), name='turma-detail'),
    path('<int:pk>/inativar/', TurmaInativarView.as_view(), name='turma-inativar'),
    path('entrar/', EntrarTurmaView.as_view(), name='turma-entrar'),
]
