
from django.contrib.auth import get_user_model
from rest_framework import serializers

from core.exceptions import ErroDeRegra
from core.permissions import PERFIS_DOCENTES

from . import messages
from .models import Turma, Matricula


Usuario = get_user_model()


class TurmaSerializer(serializers.ModelSerializer):
    curso_nome = serializers.CharField(
        source='id_curso.nome',
        read_only=True,
    )
    sigla_curso = serializers.CharField(
        source='id_curso.sigla',
        read_only=True,
    )
    nome_docente_resp = serializers.SerializerMethodField()

    id_docente_resp = serializers.PrimaryKeyRelatedField(
        queryset=Usuario.objects.filter(
            is_active=True,
            groups__name__in=PERFIS_DOCENTES,
        ).distinct()
    )

    qtd_matriculados = serializers.SerializerMethodField()
    ts_modificacao = serializers.DateTimeField(required=False)

    class Meta:
        model = Turma
        fields = [
            'id',
            'ano_letivo',
            'periodo_letivo',
            'cod_turma',
            'id_curso',
            'curso_nome',
            'sigla_curso',
            'id_docente_resp',
            'nome_docente_resp',
            'ind_nivel_tcc',
            'cod_acesso_classroom',
            'dt_limite_notas',
            'dt_inicio_letivo',
            'dt_fim_letivo',
            'ind_ativo',
            'ts_modificacao',
            'qtd_matriculados',
        ]
        read_only_fields = [
            'id',
            'cod_acesso_classroom',
            'ind_ativo',
            'qtd_matriculados',
        ]
        validators = []

    def get_nome_docente_resp(self, obj):
        return (
            obj.id_docente_resp.get_full_name()
            or obj.id_docente_resp.username
        )

    def get_qtd_matriculados(self, obj):
        return obj.matriculas.filter(
            status_matricula='ATIVA'
        ).count()

    def validate_ano_letivo(self, valor):
        if not 2000 <= valor <= 2100:
            raise serializers.ValidationError(
                'O ano letivo deve estar entre 2000 e 2100.'
            )
        return valor

    def validate_cod_turma(self, valor):
        valor = valor.strip().upper()

        if not valor:
            raise serializers.ValidationError(
                'O código da turma é obrigatório.'
            )

        return valor

    def validate(self, dados):
        instancia = self.instance

        ts_recebida = dados.pop('ts_modificacao', None)

        if instancia:
            # RN06 / FE04: concorrência otimista por timestamp.
            if (
                ts_recebida is None
                or ts_recebida != instancia.ts_modificacao
            ):
                raise ErroDeRegra(
                    messages.TURMA_M08,
                    status_code=409,
                )

        cod_turma = dados.get(
            'cod_turma',
            instancia.cod_turma if instancia else None,
        )

        ano_letivo = dados.get(
            'ano_letivo',
            instancia.ano_letivo if instancia else None,
        )

        periodo_letivo = dados.get(
            'periodo_letivo',
            instancia.periodo_letivo if instancia else None,
        )

        ofertas_existentes = Turma.objects.filter(
            cod_turma=cod_turma,
            ano_letivo=ano_letivo,
            periodo_letivo=periodo_letivo,
        )

        if instancia:
            ofertas_existentes = ofertas_existentes.exclude(
                pk=instancia.pk
            )

        # Período letivo (usado pela RN01 do UC_006): as duas datas juntas e em ordem.
        inicio = dados.get('dt_inicio_letivo', instancia.dt_inicio_letivo if instancia else None)
        fim = dados.get('dt_fim_letivo', instancia.dt_fim_letivo if instancia else None)
        if (inicio is None) != (fim is None):
            raise serializers.ValidationError({
                'dt_inicio_letivo' if inicio is None else 'dt_fim_letivo': [
                    'Informe o início e o fim do período letivo juntos.'
                ],
            })
        if inicio and fim and inicio > fim:
            raise serializers.ValidationError({
                'dt_fim_letivo': ['O fim do período letivo deve ser igual ou posterior ao início.'],
            })

        # RN02 / FE01: unicidade (cod_turma, ano_letivo, periodo_letivo).
        if ofertas_existentes.exists():
            raise ErroDeRegra(
                messages.TURMA_M05,
                status_code=409,
                campo='cod_turma',
            )

        # RN04 / FE02: nível imutável com estudantes matriculados.
        if instancia:
            novo_nivel = dados.get(
                'ind_nivel_tcc',
                instancia.ind_nivel_tcc,
            )

            if (
                novo_nivel != instancia.ind_nivel_tcc
                and instancia.matriculas.filter(
                    status_matricula='ATIVA'
                ).exists()
            ):
                raise ErroDeRegra(
                    messages.TURMA_M06,
                    status_code=422,
                )

        return dados


class MatriculaSerializer(serializers.ModelSerializer):
    nome_aluno = serializers.CharField(
        source='id_aluno.get_full_name',
        read_only=True,
    )
    email_aluno = serializers.CharField(
        source='id_aluno.email',
        read_only=True,
    )
    matricula_aluno = serializers.CharField(
        source='id_aluno.matricula',
        read_only=True,
    )
    sigla_curso_origem = serializers.CharField(
        source='id_curso_origem_aluno.sigla',
        read_only=True,
    )
    curso_diferente = serializers.SerializerMethodField()

    class Meta:
        model = Matricula
        fields = [
            'id',
            'id_aluno',
            'nome_aluno',
            'email_aluno',
            'matricula_aluno',
            'sigla_curso_origem',
            'curso_diferente',
            'tp_ingresso',
            'dt_matricula',
        ]

    def get_curso_diferente(self, obj):
        return (
            obj.id_curso_origem_aluno_id
            != obj.id_turma.id_curso_id
        )


class EntrarTurmaSerializer(serializers.Serializer):
    cod_acesso_classroom = serializers.CharField(
        max_length=9,
        required=True,
    )


class AutoInscricaoSerializer(serializers.Serializer):
    cod_acesso = serializers.CharField(max_length=20)


class InclusaoDiretaSerializer(serializers.Serializer):
    id_aluno = serializers.PrimaryKeyRelatedField(
        queryset=Usuario.objects.filter(
            is_active=True,
            groups__name='ALUNO',
        ).distinct()
    )


class RemocaoSerializer(serializers.Serializer):
    # Mesmo nome da coluna em Matricula, usado também pela view e pelo frontend.
    txt_justificativa_remocao = serializers.CharField(
        min_length=10,
        max_length=300,
        error_messages={
            'required': messages.MSG06,
            'blank': messages.MSG06,
            'min_length': messages.MSG06,
        },
    )


class MinhaMatriculaSerializer(serializers.ModelSerializer):
    cod_turma = serializers.CharField(
        source='id_turma.cod_turma',
        read_only=True,
    )
    ano_letivo = serializers.IntegerField(
        source='id_turma.ano_letivo',
        read_only=True,
    )
    periodo_letivo = serializers.IntegerField(
        source='id_turma.periodo_letivo',
        read_only=True,
    )
    ind_nivel_tcc = serializers.CharField(
        source='id_turma.ind_nivel_tcc',
        read_only=True,
    )
    sigla_curso_turma = serializers.CharField(
        source='id_turma.id_curso.sigla',
        read_only=True,
    )

    class Meta:
        model = Matricula
        fields = [
            'id',
            'id_turma',
            'cod_turma',
            'ano_letivo',
            'periodo_letivo',
            'ind_nivel_tcc',
            'sigla_curso_turma',
            'dt_matricula',
        ]
