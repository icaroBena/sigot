import re

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator
from rest_framework import serializers

from core.exceptions import ErroDeRegra

from . import messages
from .models import TrabalhoTcc, VinculoOrientacao


Usuario = get_user_model()

REGEX_DOI = re.compile(r'^10\.\d{4,9}/\S+$')
validar_url = URLValidator(schemes=['http', 'https'])


def resumo_docente(vinculo):
    if vinculo is None:
        return None

    docente = vinculo.id_docente
    perfil = getattr(docente, 'perfil_docente', None)
    return {
        'id': docente.pk,
        'nome': docente.get_full_name() or docente.email,
        'email': docente.email,
        'titulacao': perfil.titulacao if perfil else '',
        'url_lattes': perfil.url_lattes if perfil else '',
        'ind_alerta_sobrecarga': vinculo.ind_alerta_sobrecarga,
        'dt_vinculacao': vinculo.dt_vinculacao,
    }


class TrabalhoTccSerializer(serializers.ModelSerializer):
    # Dados herdados da matrícula/turma (somente leitura, RN01).
    nivel_tcc = serializers.CharField(source='id_matricula.id_turma.ind_nivel_tcc', read_only=True)
    id_turma = serializers.IntegerField(source='id_matricula.id_turma_id', read_only=True)
    cod_turma = serializers.CharField(source='id_matricula.id_turma.cod_turma', read_only=True)
    ano_letivo = serializers.IntegerField(source='id_matricula.id_turma.ano_letivo', read_only=True)
    periodo_letivo = serializers.IntegerField(source='id_matricula.id_turma.periodo_letivo', read_only=True)
    id_professor_turma = serializers.IntegerField(source='id_matricula.id_turma.id_docente_resp_id', read_only=True)
    id_aluno = serializers.IntegerField(source='id_matricula.id_aluno_id', read_only=True)
    nome_aluno = serializers.SerializerMethodField()
    email_aluno = serializers.EmailField(source='id_matricula.id_aluno.email', read_only=True)
    curso_origem = serializers.CharField(source='id_matricula.id_curso_origem_aluno.sigla', read_only=True)

    orientador = serializers.SerializerMethodField()
    coorientador = serializers.SerializerMethodField()
    # UC_006 FA01: atas aguardando o orientador.
    qtd_atas_pendentes = serializers.SerializerMethodField()

    # Entrada: o orientador vai para tb_vinculo_orientacao (decisão 5).
    id_orientador = serializers.IntegerField(write_only=True, required=False)
    id_coorientador = serializers.IntegerField(write_only=True, required=False, allow_null=True)

    ts_modificacao = serializers.DateTimeField(required=False)

    class Meta:
        model = TrabalhoTcc
        fields = [
            'id',
            'id_matricula',
            'nivel_tcc',
            'id_turma',
            'cod_turma',
            'ano_letivo',
            'periodo_letivo',
            'id_professor_turma',
            'id_aluno',
            'nome_aluno',
            'email_aluno',
            'curso_origem',
            'txt_titulo',
            'txt_subtitulo',
            'txt_area_interesse',
            'tp_modalidade',
            'st_artigo',
            'txt_obs_artigo',
            'url_link_artigo',
            'cod_doi',
            'txt_resumo',
            'orientador',
            'coorientador',
            'qtd_atas_pendentes',
            'id_orientador',
            'id_coorientador',
            'ind_ativo',
            'ts_modificacao',
        ]
        read_only_fields = ['id', 'id_matricula', 'ind_ativo']

    def get_nome_aluno(self, obj):
        aluno = obj.id_matricula.id_aluno
        return aluno.get_full_name() or aluno.email

    def get_orientador(self, obj):
        return resumo_docente(obj.vinculo_ativo('ORIENTADOR'))

    def get_coorientador(self, obj):
        return resumo_docente(obj.vinculo_ativo('COORIENTADOR'))

    def get_qtd_atas_pendentes(self, obj):
        if obj.pk is None:
            return 0
        return obj.atas.filter(status_ata='PENDENTE_VALIDACAO').count()

    def validate_txt_titulo(self, valor):
        valor = valor.strip()
        if not valor:
            raise serializers.ValidationError('Informe o título do TCC.')
        return valor

    def validate_txt_area_interesse(self, valor):
        valor = valor.strip()
        if not valor:
            raise serializers.ValidationError('Informe a área de interesse/tema.')
        return valor

    def validate(self, dados):
        instancia = self.instance

        # RN06 / FE03: concorrência otimista.
        ts_recebida = dados.pop('ts_modificacao', None)
        if instancia and (ts_recebida is None or ts_recebida != instancia.ts_modificacao):
            raise ErroDeRegra(messages.TCC_M07, status_code=409)

        def valor(campo):
            if campo in dados:
                return dados[campo]
            return getattr(instancia, campo, '') if instancia else ''

        modalidade = valor('tp_modalidade')
        situacao = valor('st_artigo')

        if modalidade == 'MONOGRAFIA':
            # Campos de artigo não se aplicam à monografia.
            for campo in ('st_artigo', 'txt_obs_artigo', 'url_link_artigo', 'cod_doi'):
                dados[campo] = ''

        elif modalidade == 'ARTIGO':
            # RN02: classificação obrigatória.
            if situacao not in ('A_SUBMETER', 'PUBLICADO'):
                raise serializers.ValidationError({'st_artigo': [messages.M_CLASSIFICACAO_ARTIGO]})

            # RN03 / FE01: artigo publicado exige observações, URL e DOI válidos.
            if situacao == 'PUBLICADO':
                erros = {}
                obs = (valor('txt_obs_artigo') or '').strip()
                url = (valor('url_link_artigo') or '').strip()
                doi = (valor('cod_doi') or '').strip()

                if not obs:
                    erros['txt_obs_artigo'] = [messages.TCC_M05]
                try:
                    validar_url(url)
                except DjangoValidationError:
                    erros['url_link_artigo'] = [messages.TCC_M05]
                if not REGEX_DOI.match(doi):
                    erros['cod_doi'] = [messages.TCC_M05]

                if erros:
                    raise serializers.ValidationError(erros)

                dados['txt_obs_artigo'] = obs
                dados['url_link_artigo'] = url
                dados['cod_doi'] = doi

        # Cadastro: orientador obrigatório.
        if instancia is None and not dados.get('id_orientador'):
            raise serializers.ValidationError({'id_orientador': ['Selecione o professor orientador.']})

        # FE02: orientador e coorientador diferentes.
        id_orientador = dados.get('id_orientador')
        if instancia is not None:
            # Na alteração o orientador não muda (troca só pelo FA02 do UC_004).
            dados.pop('id_orientador', None)
            atual = instancia.vinculo_ativo('ORIENTADOR')
            id_orientador = atual.id_docente_id if atual else None

        id_coorientador = dados.get('id_coorientador')
        if id_coorientador and id_coorientador == id_orientador:
            raise serializers.ValidationError({'id_coorientador': [messages.TCC_M06]})

        return dados


class VinculoOrientacaoSerializer(serializers.ModelSerializer):
    nome_docente = serializers.SerializerMethodField()

    class Meta:
        model = VinculoOrientacao
        fields = [
            'id',
            'id_tcc',
            'id_docente',
            'nome_docente',
            'tp_vinculo',
            'status_vinculo',
            'ind_alerta_sobrecarga',
            'txt_motivo_troca',
            'dt_vinculacao',
        ]

    def get_nome_docente(self, obj):
        return obj.id_docente.get_full_name() or obj.id_docente.email


class IndicarOrientadorSerializer(serializers.Serializer):
    """UC_004 P3/P4: POST /tccs/{id}/vinculo-orientacao/."""

    id_orientador = serializers.IntegerField()


class SubstituirOrientadorSerializer(serializers.Serializer):
    """UC_004 FA02: troca pelo Professor da Disciplina."""

    id_docente = serializers.IntegerField()
    txt_motivo_troca = serializers.CharField(
        max_length=250,
        error_messages={
            'required': messages.M_MOTIVO_OBRIGATORIO,
            'blank': messages.M_MOTIVO_OBRIGATORIO,
        },
    )
