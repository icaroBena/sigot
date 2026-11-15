
from rest_framework import serializers

from .models import Turma, InscricaoTurma


class TurmaSerializer(serializers.ModelSerializer):
    curso_nome = serializers.CharField(
        source='curso.nome',
        read_only=True
    )

    professor_nome = serializers.CharField(
        source='professor_disciplina.get_full_name',
        read_only=True
    )

    quantidade_alunos = serializers.SerializerMethodField()

    class Meta:
        model = Turma
        fields = [
            'id',
            'codigo_acesso',
            'curso',
            'curso_nome',
            'professor_disciplina',
            'professor_nome',
            'periodo_letivo',
            'nivel',
            'ind_ativo',
            'quantidade_alunos',
            'ts_modificacao',
        ]
        read_only_fields = [
            'id',
            'codigo_acesso',
            'professor_disciplina',
            'ind_ativo',
            'ts_modificacao',
        ]

    def get_quantidade_alunos(self, obj):
        return obj.inscricoes.count()


class InscricaoTurmaSerializer(serializers.ModelSerializer):
    class Meta:
        model = InscricaoTurma
        fields = [
            'id',
            'turma',
            'aluno',
            'data_ingresso',
        ]
        read_only_fields = fields



class EntrarTurmaSerializer(serializers.Serializer):
    codigo_acesso = serializers.CharField(
        max_length=9,
        required=True,
        trim_whitespace=True
    )

