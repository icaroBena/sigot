from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auditoria import registrar
from core.permissions import tem_perfil
from tccs.views import tccs_visiveis
from turmas.models import Turma

from . import messages, services
from .models import AtaReuniao
from .serializers import AtaReuniaoSerializer, DevolverAtaSerializer


def buscar_ata_visivel(usuario, pk):
    """RNF Segurança: só acessa a ata quem enxerga o TCC."""
    return get_object_or_404(
        AtaReuniao.objects.select_related(
            'id_tcc__id_matricula__id_aluno',
            'id_tcc__id_matricula__id_turma',
        ),
        pk=pk,
        id_tcc__in=tccs_visiveis(usuario).filter(ind_ativo=True),
    )


class AtasDoTccView(APIView):
    """GET: histórico de atas do TCC. POST: P1-P8 (registro pelo aluno)."""

    permission_classes = [IsAuthenticated]

    def get_tcc(self, request, pk):
        return get_object_or_404(tccs_visiveis(request.user), pk=pk, ind_ativo=True)

    def get(self, request, pk):
        tcc = self.get_tcc(request, pk)
        return Response(AtaReuniaoSerializer(tcc.atas.all(), many=True).data)

    def post(self, request, pk):
        tcc = self.get_tcc(request, pk)
        services.exigir_autor(request.user, tcc)

        serializer = AtaReuniaoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ata = services.registrar_ata(tcc, serializer.validated_data)
        registrar(request.user, 'CRIACAO', 'ATA', ata.pk)

        return Response(
            {'mensagem': messages.ATA_MSG01, 'ata': AtaReuniaoSerializer(ata).data},
            status=status.HTTP_201_CREATED,
        )


class AtaDetailView(APIView):
    """PUT: ajuste da ata pelo aluno (bloqueado se VALIDADA, FE02)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        return Response(AtaReuniaoSerializer(buscar_ata_visivel(request.user, pk)).data)

    def put(self, request, pk):
        ata = buscar_ata_visivel(request.user, pk)
        services.exigir_autor(request.user, ata.id_tcc)

        # FE02 antes de validar o corpo: a mensagem certa é a MSG05.
        if ata.status_ata == 'VALIDADA':
            raise PermissionDenied(messages.ATA_MSG05)

        serializer = AtaReuniaoSerializer(ata, data=request.data)
        serializer.is_valid(raise_exception=True)

        ata = services.atualizar_ata(ata, serializer.validated_data)
        registrar(request.user, 'EDICAO', 'ATA', ata.pk)

        return Response({'mensagem': messages.ATA_MSG01, 'ata': AtaReuniaoSerializer(ata).data})


class ValidarAtaView(APIView):
    """FA01 A1.3: PATCH /atas/{id}/validar/ (orientador titular)."""

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        ata = buscar_ata_visivel(request.user, pk)
        services.exigir_orientador_titular(request.user, ata)

        services.validar_ata(ata)
        registrar(request.user, 'VALIDACAO', 'ATA', ata.pk)

        return Response({'mensagem': messages.ATA_MSG02, 'ata': AtaReuniaoSerializer(ata).data})


class DevolverAtaView(APIView):
    """FA01 A1.4: PATCH /atas/{id}/devolver/ (orientador titular)."""

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        ata = buscar_ata_visivel(request.user, pk)
        services.exigir_orientador_titular(request.user, ata)

        serializer = DevolverAtaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        services.devolver_ata(ata, serializer.validated_data['txt_obs_devolucao'].strip())
        registrar(request.user, 'DEVOLUCAO', 'ATA', ata.pk)

        return Response({'mensagem': messages.ATA_MSG03, 'ata': AtaReuniaoSerializer(ata).data})


class AssiduidadeTurmaView(APIView):
    """FA02: GET /turmas/{id}/assiduidade/ (Professor da Disciplina responsável)."""

    permission_classes = [IsAuthenticated, tem_perfil('PROFESSOR_DISCIPLINA')]

    def get(self, request, pk):
        turma = get_object_or_404(Turma, pk=pk, id_docente_resp=request.user)

        return Response({
            'turma': {
                'id': turma.pk,
                'cod_turma': turma.cod_turma,
                'ano_letivo': turma.ano_letivo,
                'periodo_letivo': turma.periodo_letivo,
                'ind_nivel_tcc': turma.ind_nivel_tcc,
            },
            'alunos': services.assiduidade_da_turma(turma),
        })
