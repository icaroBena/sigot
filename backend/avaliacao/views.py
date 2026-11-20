from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auditoria import registrar
from core.permissions import PERFIS_DOCENTES, tem_perfil

from . import messages, services
from .models import InstrumentoAvaliacao
from .serializers import InstrumentoAvaliacaoSerializer


def permissoes_por_metodo(request):
    """RNF02: só PROFESSOR_DISCIPLINA mantém; docentes podem consultar (UC_009)."""
    if request.method in ('GET', 'HEAD', 'OPTIONS'):
        return [IsAuthenticated(), tem_perfil(*PERFIS_DOCENTES)()]
    return [IsAuthenticated(), tem_perfil('PROFESSOR_DISCIPLINA')()]


class InstrumentoListCreateView(generics.ListCreateAPIView):
    """Fluxo Principal (consulta) e FA1 (cadastro)."""

    serializer_class = InstrumentoAvaliacaoSerializer
    pagination_class = None
    filterset_fields = ['ind_vigente', 'ind_nivel_tcc', 'tp_modalidade']

    def get_permissions(self):
        return permissoes_por_metodo(self.request)

    def get_queryset(self):
        return InstrumentoAvaliacao.objects.filter(ind_ativo=True).prefetch_related('criterios')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        dados = dict(serializer.validated_data)
        criterios = dados.pop('criterios')
        instrumento = services.criar_instrumento(dados, criterios)
        registrar(request.user, 'CRIACAO', 'INSTRUMENTO_AVAL', instrumento.pk)

        return Response(
            {'mensagem': messages.INST_M01, 'instrumento': self.get_serializer(instrumento).data},
            status=status.HTTP_201_CREATED,
        )


class InstrumentoDetailView(generics.RetrieveUpdateAPIView):
    """FA2: "Editar Critérios" (UPDATE direto ou nova versão, RN02)."""

    serializer_class = InstrumentoAvaliacaoSerializer
    http_method_names = ['get', 'put', 'head', 'options']

    def get_permissions(self):
        return permissoes_por_metodo(self.request)

    def get_queryset(self):
        return InstrumentoAvaliacao.objects.filter(ind_ativo=True).prefetch_related('criterios')

    def update(self, request, *args, **kwargs):
        instrumento = self.get_object()
        serializer = self.get_serializer(instrumento, data=request.data)
        serializer.is_valid(raise_exception=True)

        dados = dict(serializer.validated_data)
        criterios = dados.pop('criterios')
        resultado = services.atualizar_instrumento(instrumento, dados, criterios)
        registrar(request.user, 'EDICAO', 'INSTRUMENTO_AVAL', resultado.pk)

        resultado.refresh_from_db()
        return Response({
            'mensagem': messages.INST_M02,
            'nova_versao': resultado.pk != instrumento.pk,
            'instrumento': self.get_serializer(resultado).data,
        })


class InstrumentoInativarView(APIView):
    """FA3: exclusão lógica (ind_ativo = 0, ind_vigente = 0)."""

    permission_classes = [IsAuthenticated, tem_perfil('PROFESSOR_DISCIPLINA')]

    def post(self, request, pk):
        instrumento = get_object_or_404(InstrumentoAvaliacao, pk=pk, ind_ativo=True)
        services.inativar_instrumento(instrumento)
        registrar(request.user, 'INATIVACAO', 'INSTRUMENTO_AVAL', instrumento.pk)
        return Response({'mensagem': messages.INST_M04})
