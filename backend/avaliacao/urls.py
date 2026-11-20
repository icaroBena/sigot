from django.urls import path

from .views import InstrumentoDetailView, InstrumentoInativarView, InstrumentoListCreateView

# Montado em /api/v1/instrumentos/ (UC_007)
urlpatterns = [
    path('', InstrumentoListCreateView.as_view(), name='instrumento-list-create'),
    path('<int:pk>/', InstrumentoDetailView.as_view(), name='instrumento-detail'),
    path('<int:pk>/inativar/', InstrumentoInativarView.as_view(), name='instrumento-inativar'),
]
