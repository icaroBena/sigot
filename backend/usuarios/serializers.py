
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

import re

from core.models import Curso
from . import messages
from .models import DocenteAreaInteresse, PerfilDocente, Usuario


REGEX_LATTES = re.compile(
    r'^(?:https?://)?(?:www\.)?lattes\.cnpq\.br/(\d{16})/?$|^(\d{16})$'
)


def normalizar_lattes(valor):
    """Aceita link ou ID de 16 dígitos e grava https://lattes.cnpq.br/ID16."""
    achado = REGEX_LATTES.match((valor or '').strip())
    if not achado:
        return None
    return f'https://lattes.cnpq.br/{achado.group(1) or achado.group(2)}'


class PerfilDocenteSerializer(serializers.ModelSerializer):
    """UC_005 P2/P6: TXT_URL_LATTES, TAG_AREAS_INTERESSE, TXT_LINHAS_PESQUISA."""

    areas = serializers.ListField(
        child=serializers.CharField(max_length=80),
        required=False,
    )

    class Meta:
        model = PerfilDocente
        fields = [
            'titulacao',
            'url_lattes',
            'txt_linhas_pesquisa',
            'areas',
            'dt_atualizacao',
            'dados_lattes',
            'dt_importacao_lattes',
        ]
        read_only_fields = ['dt_atualizacao', 'dados_lattes', 'dt_importacao_lattes']
        extra_kwargs = {
            'url_lattes': {
                'required': True,
                'allow_blank': False,
                'error_messages': {
                    'required': messages.M_LATTES_INVALIDO,
                    'blank': messages.M_LATTES_INVALIDO,
                },
            },
        }

    def to_representation(self, instancia):
        dados = super().to_representation(instancia)
        dados['areas'] = list(
            DocenteAreaInteresse.objects
            .filter(id_docente=instancia.id_docente)
            .values_list('nom_area_tag', flat=True)
        )
        return dados

    def validate_url_lattes(self, valor):
        normalizado = normalizar_lattes(valor)
        if normalizado is None:
            raise serializers.ValidationError(messages.M_LATTES_INVALIDO)
        return normalizado

    def validate_areas(self, valor):
        # Remove vazias e duplicadas (sem diferenciar maiúsculas).
        vistas = set()
        limpas = []
        for area in valor:
            area = ' '.join(area.split())
            if area and area.lower() not in vistas:
                vistas.add(area.lower())
                limpas.append(area)
        return limpas

    def validate(self, dados):
        areas = dados.get('areas', [])
        linhas = (dados.get('txt_linhas_pesquisa') or '').strip()

        # FE02: ao menos uma área ou linha de pesquisa.
        if not areas and not linhas:
            raise serializers.ValidationError({'areas': [messages.PERFIL_MSG03]})

        dados['txt_linhas_pesquisa'] = linhas
        return dados

    def update(self, instancia, dados):
        areas = dados.pop('areas', [])

        with transaction.atomic():
            for campo, valor in dados.items():
                setattr(instancia, campo, valor)
            instancia.save()

            DocenteAreaInteresse.objects.filter(id_docente=instancia.id_docente).delete()
            DocenteAreaInteresse.objects.bulk_create([
                DocenteAreaInteresse(id_docente=instancia.id_docente, nom_area_tag=area)
                for area in areas
            ])

        return instancia


class CursoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Curso
        fields = ['id', 'sigla', 'nome']


class CadastroAlunoSerializer(serializers.Serializer):
    nome = serializers.CharField(max_length=150)
    sobrenome = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    matricula = serializers.CharField(max_length=20)
    id_curso_origem = serializers.PrimaryKeyRelatedField(
        queryset=Curso.objects.all()
    )
    senha = serializers.CharField(write_only=True)
    confirmar_senha = serializers.CharField(write_only=True)

    def validate_email(self, valor):
        valor = valor.strip().lower()

        if Usuario.objects.filter(email__iexact=valor).exists():
            raise serializers.ValidationError(
                'Já existe um usuário com este e-mail.'
            )

        return valor

    def validate_matricula(self, valor):
        valor = valor.strip()

        if Usuario.objects.filter(matricula=valor).exists():
            raise serializers.ValidationError(
                'Esta matrícula já está cadastrada.'
            )

        return valor

    def validate(self, dados):
        if dados['senha'] != dados['confirmar_senha']:
            raise serializers.ValidationError({
                'confirmar_senha': 'As senhas não conferem.'
            })

        try:
            validate_password(dados['senha'])
        except DjangoValidationError as erro:
            raise serializers.ValidationError({
                'senha': list(erro.messages)
            })

        return dados

    def create(self, dados):
        with transaction.atomic():
            usuario = Usuario.objects.create_user(
                username=dados['email'],
                email=dados['email'],
                password=dados['senha'],
                first_name=dados['nome'],
                last_name=dados['sobrenome'],
                matricula=dados['matricula'],
                id_curso_origem=dados['id_curso_origem'],
            )

            grupo, _ = Group.objects.get_or_create(name='ALUNO')
            usuario.groups.add(grupo)

        return usuario


class UsuarioSerializer(serializers.ModelSerializer):
    perfis = serializers.SerializerMethodField()

    curso_origem = serializers.CharField(
        source='id_curso_origem.sigla',
        read_only=True,
        default=None
    )

    class Meta:
        model = Usuario
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'matricula',
            'curso_origem',
            'perfis'
        ]

    def get_perfis(self, obj):
        return list(obj.groups.values_list('name', flat=True))


class DocenteSerializer(serializers.ModelSerializer):
    nome = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = [
            'id',
            'nome',
            'email',
        ]

    def get_nome(self, obj):
        return obj.get_full_name() or obj.username

class AlunoSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(
        source='get_full_name',
        read_only=True,
    )
    curso_origem = serializers.CharField(
        source='id_curso_origem.sigla',
        read_only=True,
        default=None,
    )

    class Meta:
        model = Usuario
        fields = [
            'id',
            'nome',
            'email',
            'matricula',
            'curso_origem',
        ]