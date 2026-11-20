from django.urls import path

from .views import (
    ArquivoPublicoView,
    MinhaPublicacaoView,
    ModeracaoView,
    PreviaArquivoView,
    TrabalhosTcc2View,
)

# Montado em /api/v1/mural/ (UC_011)
urlpatterns = [
    path('trabalhos-tcc2/', TrabalhosTcc2View.as_view(), name='mural-trabalhos'),
    path('publicacoes/<int:pk>/<str:tipo>/', ArquivoPublicoView.as_view(), name='mural-arquivo'),
    path('previa/<int:pk>/<str:tipo>/', PreviaArquivoView.as_view(), name='mural-previa'),
    path('minha-publicacao/', MinhaPublicacaoView.as_view(), name='mural-minha-publicacao'),
    path('moderacao/', ModeracaoView.as_view(), name='mural-moderacao'),
    path('moderacao/<int:pk>/', ModeracaoView.as_view(), name='mural-moderar'),
]
