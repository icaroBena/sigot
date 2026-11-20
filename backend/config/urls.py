from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    # Autenticação JWT

    path('api/v1/turmas/', include('turmas.urls')),

    path('api/v1/matriculas/', include('turmas.matriculas_urls'),),

    path('api/v1/tccs/', include('tccs.urls')),

    path('api/v1/', include('usuarios.urls')),
    path(
        'api/v1/auth/login/',
        TokenObtainPairView.as_view(),
        name='token_obtain_pair',
    ),
    path(
        'api/v1/auth/refresh/',
        TokenRefreshView.as_view(),
        name='token_refresh',
    ),

    # Documentação da API
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path(
        'api/docs/',
        SpectacularSwaggerView.as_view(url_name='schema'),
        name='swagger-ui',
    ),
]
