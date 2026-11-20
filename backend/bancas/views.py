from django.contrib.auth import get_user_model
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auditoria import registrar
from core.permissions import tem_perfil
from tccs.models import TrabalhoTcc
from tccs.serializers import TrabalhoTccSerializer

from . import messages, services
from .models import AvaliadorExterno, BancaDefesa
from .serializers import (
    AgendarBancaSerializer,
    AvaliadorExternoSerializer,
    BancaDefesaSerializer,
    DadosAgendaSerializer,
)


Usuario = get_user_model()


def bancas_visiveis(usuario):
    perfis = set(usuario.groups.values_list('name', flat=True))
    base = BancaDefesa.objects.select_related(
        'id_tcc__id_matricula__id_turma',
        'id_tcc__id_matricula__id_aluno',
        'id_instrumento_aval',
    ).prefetch_related(
        'membros__id_docente_interno__perfil_docente',
        'membros__id_avaliador_externo',
    )

    if 'COORDENADOR_CURSO' in perfis:
        return base

    return base.filter(
        Q(id_tcc__id_matricula__id_turma__id_docente_resp=usuario)
        | Q(membros__id_docente_interno=usuario)
        | Q(id_tcc__id_matricula__id_aluno=usuario)
    ).distinct()


class BancaListCreateView(APIView):
    """GET: "Gestão de Bancas Examinadoras". POST: P1-P10 (Professor da Disciplina)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        bancas = bancas_visiveis(request.user)

        status_banca = request.query_params.get('status_banca')
        if status_banca:  # aceita vários: ?status_banca=AGENDADA,EM_ANDAMENTO
            bancas = bancas.filter(status_banca__in=status_banca.split(','))

        return Response(BancaDefesaSerializer(bancas, many=True).data)

    def post(self, request):
        if not request.user.groups.filter(name='PROFESSOR_DISCIPLINA').exists():
            return Response(
                {'detail': messages.M_SOMENTE_PROFESSOR},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = AgendarBancaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dados = dict(serializer.validated_data)

        tcc = get_object_or_404(TrabalhoTcc, pk=dados.pop('id_tcc'), ind_ativo=True)
        services.exigir_professor_da_turma(request.user, tcc)

        ids_docentes = list(dict.fromkeys(dados.pop('ids_docentes')))
        ids_externos = list(dict.fromkeys(dados.pop('ids_externos')))

        docentes = list(
            Usuario.objects.filter(pk__in=ids_docentes).select_related('perfil_docente')
        )
        externos = list(AvaliadorExterno.objects.filter(pk__in=ids_externos))
        if len(docentes) != len(ids_docentes) or len(externos) != len(ids_externos):
            return Response(
                {'detail': 'Há membros da banca inexistentes.', 'campo': 'membros'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        banca = services.agendar_banca(tcc, dados, docentes, externos)
        registrar(request.user, 'CRIACAO', 'BANCA', banca.pk)

        return Response(
            {'mensagem': messages.BANCA_MSG01, 'banca': BancaDefesaSerializer(banca).data},
            status=status.HTTP_201_CREATED,
        )


class BancaDetailView(APIView):
    """GET: detalhes. PUT: FA02 "Reagendar / Editar"."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        banca = get_object_or_404(bancas_visiveis(request.user), pk=pk)
        return Response(BancaDefesaSerializer(banca).data)

    def put(self, request, pk):
        banca = get_object_or_404(BancaDefesa, pk=pk)
        services.exigir_professor_da_turma(request.user, banca.id_tcc)

        serializer = DadosAgendaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        banca = services.reagendar_banca(banca, dict(serializer.validated_data))
        registrar(request.user, 'EDICAO', 'BANCA', banca.pk)

        banca = bancas_visiveis(request.user).get(pk=banca.pk)
        return Response({'mensagem': messages.BANCA_MSG02, 'banca': BancaDefesaSerializer(banca).data})


class TrabalhosDisponiveisView(APIView):
    """CMB_TRABALHO_ALUNO: trabalhos das turmas do professor, com orientador e sem banca agendada."""

    permission_classes = [IsAuthenticated, tem_perfil('PROFESSOR_DISCIPLINA')]

    def get(self, request):
        tccs = (
            TrabalhoTcc.objects
            .filter(
                ind_ativo=True,
                id_matricula__status_matricula='ATIVA',
                id_matricula__id_turma__ind_ativo=True,
                id_matricula__id_turma__id_docente_resp=request.user,
                vinculos__tp_vinculo='ORIENTADOR',
                vinculos__status_vinculo='ATIVO',
            )
            .exclude(bancas__status_banca__in=['AGENDADA', 'EM_ANDAMENTO', 'CONCLUIDA'])
            .select_related('id_matricula__id_turma', 'id_matricula__id_aluno', 'id_matricula__id_curso_origem_aluno')
            .distinct()
            .order_by('id_matricula__id_aluno__first_name')
        )
        return Response(TrabalhoTccSerializer(tccs, many=True).data)


class AvaliadoresExternosView(APIView):
    """FA01: busca e cadastro de avaliador externo (TB_AVALIADOR_EXTERNO)."""

    permission_classes = [IsAuthenticated, tem_perfil('PROFESSOR_DISCIPLINA')]

    def get(self, request):
        externos = AvaliadorExterno.objects.all()
        busca = request.query_params.get('search', '').strip()
        if busca:
            externos = externos.filter(Q(nom_completo__icontains=busca) | Q(email_externo__icontains=busca))
        return Response(AvaliadorExternoSerializer(externos[:50], many=True).data)

    def post(self, request):
        serializer = AvaliadorExternoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dados = serializer.validated_data

        # Mesmo e-mail: atualiza e reaproveita o cadastro existente.
        externo, criado = AvaliadorExterno.objects.update_or_create(
            email_externo=dados['email_externo'],
            defaults={
                'nom_completo': dados['nom_completo'],
                'titulacao': dados['titulacao'],
                'instituicao_origem': dados['instituicao_origem'],
            },
        )
        return Response(
            AvaliadorExternoSerializer(externo).data,
            status=status.HTTP_201_CREATED if criado else status.HTTP_200_OK,
        )
