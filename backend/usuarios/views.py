import json

from django.contrib.auth.models import Group
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.filters import SearchFilter
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import Curso
from core.permissions import PERFIS_DOCENTES, tem_perfil

from . import lattes, messages
from .models import DocenteAreaInteresse, PerfilDocente, Usuario
from .serializers import (
    AlunoSerializer,
    CadastroAlunoSerializer,
    CursoSerializer,
    PerfilDocenteSerializer,
    UsuarioSerializer,
    DocenteSerializer,
)


class PerfilDocenteView(generics.RetrieveUpdateAPIView):
    """UC_005 P1-P6: "Meu Perfil Acadêmico / Áreas de Orientação".

    Edição manual (P5). A importação do XML do Lattes (P3/P4) está em
    LattesPreviaView / LattesConfirmarView.
    """

    serializer_class = PerfilDocenteSerializer
    permission_classes = [IsAuthenticated, tem_perfil(*PERFIS_DOCENTES)]
    http_method_names = ['get', 'put', 'head', 'options']

    def get_object(self):
        perfil, _ = PerfilDocente.objects.get_or_create(id_docente=self.request.user)
        return perfil

    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_object(), data=request.data)
        serializer.is_valid(raise_exception=True)
        perfil = serializer.save()

        return Response({
            'mensagem': messages.PERFIL_MSG01,
            'perfil': self.get_serializer(perfil).data,
        })


def resposta_erro_lattes(erro):
    """FE01 do UC_005: MSG02 + o motivo; os campos manuais seguem liberados."""
    return Response(
        {'detail': messages.PERFIL_MSG02, 'motivo': str(erro)},
        status=422,
    )


def _preparar_importacao(request):
    perfil, _ = PerfilDocente.objects.get_or_create(id_docente=request.user)
    areas_atuais = list(
        DocenteAreaInteresse.objects
        .filter(id_docente=request.user)
        .values_list('nom_area_tag', flat=True)
    )
    conteudo = lattes.ler_arquivo(request.FILES.get('arquivo'))
    extraido = lattes.extrair(conteudo)
    mudancas = lattes.propor_mudancas(perfil, areas_atuais, extraido)
    return perfil, areas_atuais, extraido, mudancas


class LattesPreviaView(APIView):
    """UC_005 P4: POST multipart {arquivo} -> prévia, sem gravar nada."""

    permission_classes = [IsAuthenticated, tem_perfil(*PERFIS_DOCENTES)]

    def post(self, request):
        try:
            _, _, extraido, mudancas = _preparar_importacao(request)
        except lattes.ErroLattes as erro:
            return resposta_erro_lattes(erro)

        return Response({'extraido': extraido, 'mudancas': mudancas})


class LattesConfirmarView(APIView):
    """UC_005 P5/P6: POST multipart {arquivo, areas?} -> aplica a importação.

    `areas` (opcional, JSON) = lista das áreas novas escolhidas na prévia;
    sem ela, todas as áreas novas são aplicadas. Nada é removido.
    """

    permission_classes = [IsAuthenticated, tem_perfil(*PERFIS_DOCENTES)]

    def post(self, request):
        try:
            perfil, areas_atuais, extraido, mudancas = _preparar_importacao(request)
        except lattes.ErroLattes as erro:
            return resposta_erro_lattes(erro)

        areas_novas = mudancas['areas_novas']
        escolhidas = request.data.get('areas')
        if escolhidas:
            try:
                selecao = {a.lower() for a in json.loads(escolhidas)}
            except (ValueError, TypeError, AttributeError):
                return Response({'detail': 'Lista de áreas inválida.'}, status=400)
            areas_novas = [a for a in areas_novas if a.lower() in selecao]

        # FE02: o perfil não pode ficar sem área nem linha de pesquisa.
        if not (areas_atuais or areas_novas or mudancas['txt_linhas_pesquisa']):
            return Response({'detail': messages.PERFIL_MSG03}, status=422)

        with transaction.atomic():
            perfil.titulacao = mudancas['titulacao']['nova']
            perfil.url_lattes = mudancas['url_lattes']['nova']
            perfil.txt_linhas_pesquisa = mudancas['txt_linhas_pesquisa']
            perfil.dados_lattes = lattes.resumo_para_perfil(extraido)
            perfil.dt_importacao_lattes = timezone.now()
            perfil.save()

            DocenteAreaInteresse.objects.bulk_create([
                DocenteAreaInteresse(id_docente=request.user, nom_area_tag=area)
                for area in areas_novas
            ])

        return Response({
            'mensagem': messages.PERFIL_MSG01,
            'perfil': PerfilDocenteSerializer(perfil).data,
            'avisos': mudancas['avisos'],
        })


class PerfilAcademicoPublicoView(APIView):
    """UC_005 FA01: "Ver perfil" do docente no painel de Match (somente leitura)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        docente = get_object_or_404(
            Usuario.objects.filter(is_active=True, groups__name__in=PERFIS_DOCENTES).distinct(),
            pk=pk,
        )
        perfil = PerfilDocente.objects.filter(id_docente=docente).first()
        dados = perfil.dados_lattes if perfil else {}

        return Response({
            'id': docente.pk,
            'nome': docente.get_full_name() or docente.email,
            'email': docente.email,
            'titulacao': perfil.titulacao if perfil else '',
            'url_lattes': perfil.url_lattes if perfil else '',
            'linhas_pesquisa': perfil.txt_linhas_pesquisa if perfil else '',
            'areas': list(docente.areas_interesse.values_list('nom_area_tag', flat=True)),
            'formacao': dados.get('formacao', []),
            'artigos': dados.get('artigos', []),
            'total_artigos': dados.get('total_artigos', 0),
            'projetos': dados.get('projetos', []),
            'total_projetos': dados.get('total_projetos', 0),
            'dt_importacao_lattes': perfil.dt_importacao_lattes if perfil else None,
        })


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
