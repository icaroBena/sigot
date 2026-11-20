
from django.urls import path

from .views import (
    AutoInscricaoView,
    MinhasMatriculasView,
)

urlpatterns = [
    path(
        'auto-inscricao/',
        AutoInscricaoView.as_view(),
        name='matricula-auto-inscricao',
    ),
    path(
        'minhas/',
        MinhasMatriculasView.as_view(),
        name='minhas-matriculas',
    ),
]
