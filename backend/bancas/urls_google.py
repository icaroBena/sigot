from django.urls import path

from .views_google import (
    GoogleCallbackView,
    GoogleConectarView,
    GoogleDesconectarView,
    GoogleSincronizarView,
    GoogleStatusView,
)

# Montado em /api/v1/google/ (UC_008)
urlpatterns = [
    path('status/', GoogleStatusView.as_view(), name='google-status'),
    path('conectar/', GoogleConectarView.as_view(), name='google-conectar'),
    path('callback/', GoogleCallbackView.as_view(), name='google-callback'),
    path('sincronizar/', GoogleSincronizarView.as_view(), name='google-sincronizar'),
    path('desconectar/', GoogleDesconectarView.as_view(), name='google-desconectar'),
]
