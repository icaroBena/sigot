from django.urls import path

from .views_defesa import (
    PlanilhaRascunhoView,
    PlanilhaSubmeterView,
    PlanilhaView,
    VerificarDocumentoView,
)

# UC_009: rotas por link seguro (sem login) e verificação pública.
urlpatterns = [
    path('planilha/<str:token>/', PlanilhaView.as_view(), name='planilha'),
    path('planilha/<str:token>/rascunho/', PlanilhaRascunhoView.as_view(), name='planilha-rascunho'),
    path('planilha/<str:token>/submeter/', PlanilhaSubmeterView.as_view(), name='planilha-submeter'),
    path('documentos/verificar/<str:codigo>/', VerificarDocumentoView.as_view(), name='documento-verificar'),
]
