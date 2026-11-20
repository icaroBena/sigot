from django.urls import path

from atas.views import AtasDoTccView

from .views import (
    MeuTccView,
    SubstituirOrientadorView,
    TccCancelarView,
    TccDetailView,
    TccListCreateView,
    VinculoOrientacaoView,
)

urlpatterns = [
    path('', TccListCreateView.as_view(), name='tcc-list-create'),
    path('meu/', MeuTccView.as_view(), name='tcc-meu'),
    path('<int:pk>/', TccDetailView.as_view(), name='tcc-detail'),
    path('<int:pk>/cancelar/', TccCancelarView.as_view(), name='tcc-cancelar'),
    path('<int:pk>/atas/', AtasDoTccView.as_view(), name='tcc-atas'),  # UC_006
    path(
        '<int:pk>/vinculo-orientacao/',
        VinculoOrientacaoView.as_view(),
        name='tcc-vinculo-orientacao',
    ),
    path(
        '<int:pk>/substituir-orientador/',
        SubstituirOrientadorView.as_view(),
        name='tcc-substituir-orientador',
    ),
]
