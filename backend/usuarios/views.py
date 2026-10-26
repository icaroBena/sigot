from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from core.models import Curso
from .serializers import CadastroAlunoSerializer, CursoSerializer, UsuarioSerializer


class CadastroAlunoView(generics.CreateAPIView):
    serializer_class = CadastroAlunoSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = serializer.save()
        return Response(UsuarioSerializer(usuario).data, status=status.HTTP_201_CREATED)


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