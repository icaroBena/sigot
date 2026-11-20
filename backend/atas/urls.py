from django.urls import path

from .views import AtaDetailView, DevolverAtaView, ValidarAtaView

# Montado em /api/v1/atas/
urlpatterns = [
    path('<int:pk>/', AtaDetailView.as_view(), name='ata-detail'),
    path('<int:pk>/validar/', ValidarAtaView.as_view(), name='ata-validar'),
    path('<int:pk>/devolver/', DevolverAtaView.as_view(), name='ata-devolver'),
]
