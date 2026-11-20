from django.urls import path

from .views import AlertasSobrecargaView, ResumoDashboardView

# Montado em /api/v1/dashboards/
urlpatterns = [
    path('alertas-sobrecarga/', AlertasSobrecargaView.as_view(), name='dashboard-alertas-sobrecarga'),
    path('resumo/', ResumoDashboardView.as_view(), name='dashboard-resumo'),
]
