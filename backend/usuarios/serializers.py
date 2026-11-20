
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from core.models import Curso
from .models import Usuario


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