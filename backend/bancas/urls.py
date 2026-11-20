from django.urls import path

from .views import (
    AvaliadoresExternosView,
    BancaDetailView,
    BancaListCreateView,
    TrabalhosDisponiveisView,
)
from .views_defesa import (
    AtaPdfView,
    AvaliacaoIndividualView,
    ConsolidarBancaView,
    DeclaracaoPdfView,
    EncaminharTcc2View,
    MinhaPlanilhaView,
)

# Montado em /api/v1/bancas/ (UC_008 e UC_009)
urlpatterns = [
    path('', BancaListCreateView.as_view(), name='banca-list-create'),
    path('trabalhos-disponiveis/', TrabalhosDisponiveisView.as_view(), name='banca-trabalhos'),
    path('avaliadores-externos/', AvaliadoresExternosView.as_view(), name='banca-externos'),
    path('<int:pk>/', BancaDetailView.as_view(), name='banca-detail'),
    # UC_009
    path('<int:pk>/minha-planilha/', MinhaPlanilhaView.as_view(), name='banca-minha-planilha'),
    path('<int:pk>/avaliacoes-individuais/', AvaliacaoIndividualView.as_view(), name='banca-avaliacao-individual'),
    path('<int:pk>/consolidar/', ConsolidarBancaView.as_view(), name='banca-consolidar'),
    path('<int:pk>/ata/', AtaPdfView.as_view(), name='banca-ata'),
    path('<int:pk>/declaracao/', DeclaracaoPdfView.as_view(), name='banca-declaracao'),
    path('<int:pk>/encaminhar-tcc2/', EncaminharTcc2View.as_view(), name='banca-encaminhar-tcc2'),
]
