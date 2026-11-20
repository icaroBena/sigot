from django.contrib.auth.models import Group

from rest_framework import generics, status
from rest_framework.filters import SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from core.models import Curso
from core.permissions import PERFIS_DOCENTES, tem_perfil

from .models import Usuario
from .serializers import (
    AlunoSerializer,
    CadastroAlunoSerializer,
    CursoSerializer,
    UsuarioSerializer,
    DocenteSerializer,
)


class CadastroAlunoView(generics.CreateAPIView):
    serializer_class = CadastroAlunoSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = serializer.save()

        return Response(
            UsuarioSerializer(usuario).data,
            status=status.HTTP_201_CREATED
        )


class MeView(generics.RetrieveAPIView):
    serializer_class = UsuarioSerializer

    def get_object(self):
        return self.request.user


class CursoListView(generics.ListAPIView):
    serializer_class = CursoSerializer
    queryset = Curso.objects.order_by('sigla')
    permission_classes = [AllowAny]
    authentication_classes = []
    pagination_class = None


class DocenteListView(generics.ListAPIView):
    serializer_class = DocenteSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None
    filter_backends = [SearchFilter]
    search_fields = [
        'first_name',
        'last_name',
        'email',
    ]

    def get_queryset(self):
        return (
            Usuario.objects.filter(
                is_active=True,
                groups__name__in=PERFIS_DOCENTES
            )
            .distinct()
            .order_by('first_name', 'last_name')
        )


class AlunoBuscaView(generics.ListAPIView):
    serializer_class = AlunoSerializer
    permission_classes = [tem_perfil('PROFESSOR_DISCIPLINA')]
    filter_backends = [SearchFilter]
    search_fields = [
        'first_name',
        'last_name',
        'email',
        'matricula',
    ]

    def get_queryset(self):
        return Usuario.objects.filter(
            is_active=True,
            groups__name='ALUNO',
        ).select_related(
            'id_curso_origem'
        ).order_by(
            'first_name',
            'last_name',
        )
