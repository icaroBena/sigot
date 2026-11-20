

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework import generics, status, serializers
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, inline_serializer

from core.auditoria import registrar
from core.exceptions import ErroDeRegra
from core.permissions import tem_perfil

from . import messages
from .models import Turma, Matricula

from .serializers import (
    TurmaSerializer,
    MatriculaSerializer,
    EntrarTurmaSerializer,
    AutoInscricaoSerializer,
    InclusaoDiretaSerializer,
    RemocaoSerializer,
    MinhaMatriculaSerializer,
)

from .services import (
    normalizar_codigo,
    matricular,
    remover_matricula,
    turma_tem_movimentacao,
)


def exigir_responsavel(request, turma):
    if turma.id_docente_resp_id != request.user.id:
        raise PermissionDenied(
            messages.M_NAO_RESPONSAVEL
        )


def converter_erro_django(erro):
    return ValidationError(
        detail=erro.message_dict
        if hasattr(erro, 'message_dict')
        else erro.messages
    )


class TurmaListCreateView(generics.ListCreateAPIView):
    serializer_class = TurmaSerializer
    permission_classes = [IsAuthenticated]

    # UC_001, Fluxo Principal passo 2: filtros de Ano, Período, Curso e Nível.
    filterset_fields = [
        'ano_letivo',
        'periodo_letivo',
        'id_curso',
        'ind_nivel_tcc',
    ]

    def get_queryset(self):
        usuario = self.request.user

        turmas = Turma.objects.filter(
            ind_ativo=True
        ).select_related(
            'id_curso',
            'id_docente_resp'
        )

        if usuario.groups.filter(
            name='PROFESSOR_DISCIPLINA'
        ).exists():
            return turmas.filter(
                id_docente_resp=usuario
            )

        if usuario.groups.filter(name='ALUNO').exists():
            return turmas.filter(
                matriculas__id_aluno=usuario,
                matriculas__status_matricula='ATIVA'
            ).distinct()

        return Turma.objects.none()

    def get_permissions(self):
        if self.request.method == 'POST':
            return [
                IsAuthenticated(),
                tem_perfil('PROFESSOR_DISCIPLINA')()
            ]

        return super().get_permissions()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                turma = serializer.save()
                registrar(request.user, 'CRIACAO', 'TURMA', turma.pk)

        except IntegrityError:
            # Corrida entre dois cadastros iguais: a constraint do banco barra.
            raise ErroDeRegra(
                messages.TURMA_M05,
                status_code=409,
                campo='cod_turma',
            )

        except DjangoValidationError as erro:
            raise converter_erro_django(erro)

        # FA1 passo 6: M01 + código de acesso gerado.
        return Response(
            {
                'mensagem': messages.TURMA_M01,
                'turma': self.get_serializer(turma).data,
            },
            status=status.HTTP_201_CREATED,
        )


class TurmaDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = TurmaSerializer
    permission_classes = [
        IsAuthenticated,
        tem_perfil('PROFESSOR_DISCIPLINA'),
    ]
    http_method_names = ['get', 'put', 'head', 'options']

    def get_queryset(self):
        return Turma.objects.filter(
            id_docente_resp=self.request.user,
            ind_ativo=True,
        ).select_related(
            'id_curso',
            'id_docente_resp'
        )

    def update(self, request, *args, **kwargs):
        instancia = self.get_object()
        serializer = self.get_serializer(instancia, data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                turma = serializer.save()
                registrar(request.user, 'EDICAO', 'TURMA', turma.pk)

        except IntegrityError:
            raise ErroDeRegra(
                messages.TURMA_M05,
                status_code=409,
                campo='cod_turma',
            )

        except DjangoValidationError as erro:
            raise converter_erro_django(erro)

        # FA2 passo 6: M02.
        return Response(
            {
                'mensagem': messages.TURMA_M02,
                'turma': self.get_serializer(turma).data,
            },
            status=status.HTTP_200_OK,
        )


class TurmaInativarView(APIView):
    permission_classes = [
        IsAuthenticated,
        tem_perfil('PROFESSOR_DISCIPLINA'),
    ]

    def post(self, request, pk):
        turma = get_object_or_404(
            Turma,
            pk=pk,
            id_docente_resp=request.user,
            ind_ativo=True,
        )

        # RN05 / FE03: bloqueia se houver atas ou bancas vinculadas.
        if turma_tem_movimentacao(turma):
            raise ErroDeRegra(messages.TURMA_M07, status_code=422)

        with transaction.atomic():
            turma.ind_ativo = False
            turma.save(update_fields=['ind_ativo', 'ts_modificacao'])
            registrar(request.user, 'INATIVACAO', 'TURMA', turma.pk)

        return Response(
            {'mensagem': messages.TURMA_M04},
            status=status.HTTP_200_OK,
        )



class EntrarTurmaView(APIView):
    permission_classes = [
        IsAuthenticated,
        tem_perfil('ALUNO'),
    ]

    @extend_schema(
        request=EntrarTurmaSerializer,
        responses={201: serializers.DictField()},
    )
    def post(self, request):
        serializer = EntrarTurmaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        codigo = normalizar_codigo(
            serializer.validated_data['cod_acesso_classroom']
        )

        if codigo is None:
            raise ErroDeRegra(
                messages.MSG04,
                status_code=404,
            )

        turma = Turma.objects.filter(
            cod_acesso_classroom=codigo,
            ind_ativo=True,
        ).first()

        if turma is None:
            raise ErroDeRegra(
                messages.MSG04,
                status_code=404,
            )

        matricula = matricular(
            aluno=request.user,
            turma=turma,
            tipo_ingresso='CODIGO_ACESSO',
        )

        return Response(
            {
                'mensagem': messages.MSG01.format(
                    NIVEL_TCC=turma.ind_nivel_tcc
                ),
                'matricula': MatriculaSerializer(matricula).data,
            },
            status=status.HTTP_201_CREATED,
        )



class AutoInscricaoView(APIView):
    permission_classes = [
        IsAuthenticated,
        tem_perfil('ALUNO'),
    ]

    @extend_schema(
        request=AutoInscricaoSerializer,
        responses={201: serializers.DictField()},
    )
    def post(self, request):
        serializer = AutoInscricaoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        codigo = normalizar_codigo(
            serializer.validated_data['cod_acesso']
        )

        if codigo is None:
            raise ErroDeRegra(
                messages.MSG04,
                status_code=404,
            )

        turma = Turma.objects.filter(
            cod_acesso_classroom=codigo,
            ind_ativo=True,
        ).first()

        if turma is None:
            raise ErroDeRegra(
                messages.MSG04,
                status_code=404,
            )

        matricula = matricular(
            aluno=request.user,
            turma=turma,
            tipo_ingresso='CODIGO_ACESSO',
        )

        return Response(
            {
                'mensagem': messages.MSG01.format(
                    NIVEL_TCC=turma.ind_nivel_tcc
                ),
                'matricula': MatriculaSerializer(matricula).data,
            },
            status=status.HTTP_201_CREATED,
        )


class MinhasMatriculasView(generics.ListAPIView):
    serializer_class = MinhaMatriculaSerializer
    permission_classes = [
        IsAuthenticated,
        tem_perfil('ALUNO'),
    ]

    def get_queryset(self):
        return Matricula.objects.filter(
            id_aluno=self.request.user,
            status_matricula='ATIVA',
        ).select_related(
            'id_turma',
            'id_turma__id_curso',
        ).order_by('-dt_matricula')


class MatriculasTurmaView(APIView):
    permission_classes = [
        IsAuthenticated,
        tem_perfil('PROFESSOR_DISCIPLINA'),
    ]

    def get(self, request, pk):
        turma = get_object_or_404(
            Turma,
            pk=pk,
        )

        exigir_responsavel(request, turma)

        matriculas = Matricula.objects.filter(
            id_turma=turma,
            status_matricula='ATIVA',
        ).select_related(
            'id_aluno',
            'id_curso_origem_aluno',
        ).order_by('id_aluno__first_name', 'id_aluno__last_name')

        serializer = MatriculaSerializer(
            matriculas,
            many=True,
        )

        return Response(serializer.data)


    def post(self, request, pk):
        turma = get_object_or_404(
            Turma,
            pk=pk,
        )

        exigir_responsavel(request, turma)

        serializer = InclusaoDiretaSerializer(
            data=request.data,
        )
        serializer.is_valid(raise_exception=True)

        matricula = matricular(
            aluno=serializer.validated_data['id_aluno'],
            turma=turma,
            tipo_ingresso='INCLUSAO_DIRETA',
        )

        return Response(
            {
                'mensagem': messages.MSG02,
                'matricula': MatriculaSerializer(matricula).data,
            },
            status=status.HTTP_201_CREATED,
        )

class RemoverMatriculaView(APIView):
    permission_classes = [
        IsAuthenticated,
        tem_perfil('PROFESSOR_DISCIPLINA'),
    ]

    def post(self, request, pk, id_aluno):
        turma = get_object_or_404(
            Turma,
            pk=pk,
        )

        exigir_responsavel(request, turma)

        serializer = RemocaoSerializer(
            data=request.data,
        )
        serializer.is_valid(raise_exception=True)

        remover_matricula(
            turma=turma,
            id_aluno=id_aluno,
            justificativa=serializer.validated_data[
                'txt_justificativa_remocao'
            ],
        )

        return Response(
            {
                'mensagem': messages.MSG03,
            },
            status=status.HTTP_200_OK,
        )
