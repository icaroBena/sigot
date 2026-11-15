
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404

from .serializers import TurmaSerializer, EntrarTurmaSerializer
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError

from core.permissions import tem_perfil
from .models import Turma, InscricaoTurma
from .serializers import TurmaSerializer


class TurmaListCreateView(generics.ListCreateAPIView):
    serializer_class = TurmaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        usuario = self.request.user

        if usuario.groups.filter(name='PROFESSOR_DISCIPLINA').exists():
            return Turma.objects.filter(
                professor_disciplina=usuario
            ).select_related('curso', 'professor_disciplina')

        if usuario.groups.filter(name='ALUNO').exists():
            return Turma.objects.filter(
                inscricoes__aluno=usuario
            ).select_related('curso', 'professor_disciplina').distinct()

        return Turma.objects.none()

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), tem_perfil('PROFESSOR_DISCIPLINA')()]
        return super().get_permissions()

    def perform_create(self, serializer):
        serializer.save(professor_disciplina=self.request.user)


class TurmaDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = TurmaSerializer
    permission_classes = [
        IsAuthenticated,
        tem_perfil('PROFESSOR_DISCIPLINA'),
    ]

    def get_queryset(self):
        return Turma.objects.filter(
            professor_disciplina=self.request.user
        )

    def perform_update(self, serializer):
        try:
            serializer.save()
        except DjangoValidationError as erro:
            raise ValidationError(
                detail=erro.message_dict
                if hasattr(erro, 'message_dict')
                else erro.messages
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
            professor_disciplina=request.user,
        )

        turma.ind_ativo = False
        turma.save()

        return Response(
            {'mensagem': 'Turma inativada com sucesso.'},
            status=status.HTTP_200_OK,
        )



class EntrarTurmaView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=EntrarTurmaSerializer,
        responses={
            201: inline_serializer(
                name='EntrarTurmaResponse',
                fields={
                    'mensagem': serializers.CharField(),
                    'turma': TurmaSerializer(),
                }
            )
        }
    )
    def post(self, request):
        serializer = EntrarTurmaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        codigo = serializer.validated_data[
            'codigo_acesso'
        ].strip().upper()

        if not codigo:
            raise ValidationError({
                'codigo_acesso': 'Informe o código de acesso da turma.'
            })

        turma = get_object_or_404(
            Turma,
            codigo_acesso=codigo,
            ind_ativo=True,
        )

        if not request.user.groups.filter(
            name='ALUNO'
        ).exists():
            raise PermissionDenied(
                'Somente alunos podem ingressar em uma turma.'
            )

        try:
            with transaction.atomic():
                inscricao, criada = InscricaoTurma.objects.get_or_create(
                    turma=turma,
                    aluno=request.user,
                )
        except IntegrityError:
            raise ValidationError(
                'Não foi possível concluir a inscrição.'
            )

        if not criada:
            raise ValidationError(
                'Você já está inscrito nesta turma.'
            )

        return Response(
            {
                'mensagem': 'Você entrou na turma com sucesso.',
                'turma': TurmaSerializer(turma).data,
            },
            status=status.HTTP_201_CREATED,
        )

