from django.urls import path

from .views import RelatorioDadosView, RelatorioExportarView

# Montado em /api/v1/relatorios/ (UC_010 FA01)
urlpatterns = [
    path('dados/', RelatorioDadosView.as_view(), name='relatorio-dados'),
    path('exportar/', RelatorioExportarView.as_view(), name='relatorio-exportar'),
]
