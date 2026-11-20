from rest_framework import serializers

from .models import AvaliadorExterno, BancaDefesa, MembroBanca


class AvaliadorExternoSerializer(serializers.ModelSerializer):
    """FA01 / RN04 / FE03: nome, e-mail válido, titulação e instituição."""

    class Meta:
        model = AvaliadorExterno
        fields = ['id', 'nom_completo', 'email_externo', 'titulacao', 'instituicao_origem']
        extra_kwargs = {
            # O e-mail repetido reaproveita o cadastro (tratado na view).
            'email_externo': {'validators': []},
        }

    def validate_nom_completo(self, valor):
        valor = ' '.join(valor.split())
        if not valor:
            raise serializers.ValidationError('Informe o nome completo do avaliador externo.')
        return valor

    def validate_email_externo(self, valor):
        return valor.strip().lower()


class MembroBancaSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(read_only=True)
    email = serializers.CharField(read_only=True)
    papel = serializers.CharField(source='get_tp_papel_banca_display', read_only=True)
    titulacao = serializers.SerializerMethodField()
    instituicao = serializers.SerializerMethodField()

    class Meta:
        model = MembroBanca
        fields = [
            'id', 'tp_papel_banca', 'papel', 'nome', 'email', 'titulacao', 'instituicao',
            'id_docente_interno', 'id_avaliador_externo', 'vl_nota_individual',
            'ind_submetido', 'dt_submissao',
        ]

    def get_titulacao(self, obj):
        if obj.id_avaliador_externo_id:
            return obj.id_avaliador_externo.get_titulacao_display()
        perfil = getattr(obj.id_docente_interno, 'perfil_docente', None)
        return perfil.titulacao if perfil else ''

    def get_instituicao(self, obj):
        if obj.id_avaliador_externo_id:
            return obj.id_avaliador_externo.instituicao_origem
        return 'UEA'


class BancaDefesaSerializer(serializers.ModelSerializer):
    titulo_tcc = serializers.CharField(source='id_tcc.txt_titulo', read_only=True)
    nome_aluno = serializers.SerializerMethodField()
    nivel_tcc = serializers.CharField(source='id_tcc.id_matricula.id_turma.ind_nivel_tcc', read_only=True)
    cod_turma = serializers.CharField(source='id_tcc.id_matricula.id_turma.cod_turma', read_only=True)
    id_turma = serializers.IntegerField(source='id_tcc.id_matricula.id_turma_id', read_only=True)
    dt_limite_notas = serializers.DateField(source='id_tcc.id_matricula.id_turma.dt_limite_notas', read_only=True)
    nom_instrumento = serializers.CharField(source='id_instrumento_aval.nom_instrumento', read_only=True)
    membros = MembroBancaSerializer(many=True, read_only=True)
    id_professor_turma = serializers.IntegerField(
        source='id_tcc.id_matricula.id_turma.id_docente_resp_id', read_only=True,
    )
    resultado = serializers.CharField(source='get_ind_resultado_display', read_only=True)
    # UC_009 FA01 / RN03
    motivo_inelegivel_tcc2 = serializers.SerializerMethodField()
    transicao_tcc2 = serializers.SerializerMethodField()
    cod_verificacao_ata = serializers.SerializerMethodField()

    class Meta:
        model = BancaDefesa
        fields = [
            'id', 'id_tcc', 'titulo_tcc', 'nome_aluno', 'nivel_tcc', 'cod_turma', 'id_turma',
            'id_professor_turma', 'dt_limite_notas', 'id_instrumento_aval', 'nom_instrumento',
            'dt_defesa', 'hr_inicio', 'hr_fim', 'txt_local_link',
            'status_banca', 'vl_media_final', 'ind_resultado', 'resultado', 'txt_ressalvas',
            'dt_consolidacao', 'membros', 'ts_modificacao',
            'motivo_inelegivel_tcc2', 'transicao_tcc2', 'cod_verificacao_ata',
        ]

    def get_nome_aluno(self, obj):
        aluno = obj.id_tcc.aluno
        return aluno.get_full_name() or aluno.email

    def get_motivo_inelegivel_tcc2(self, obj):
        from .defesa import motivo_inelegibilidade

        return motivo_inelegibilidade(obj)

    def get_transicao_tcc2(self, obj):
        transicao = getattr(obj.id_tcc, 'transicao_tcc2', None)
        if transicao is None:
            return None
        return {
            'status': transicao.get_status_transicao_display(),
            'ano_periodo_destino': transicao.ano_periodo_destino,
            'vl_nota_reproduzida': transicao.vl_nota_reproduzida,
        }

    def get_cod_verificacao_ata(self, obj):
        ata = obj.documentos.filter(tp_documento='ATA').first()
        return ata.cod_verificacao if ata else None


class DadosAgendaSerializer(serializers.Serializer):
    """P4 / FA02: data, horário e local."""

    dt_defesa = serializers.DateField()
    hr_inicio = serializers.TimeField()
    hr_fim = serializers.TimeField()
    txt_local_link = serializers.CharField(max_length=200)

    def validate_txt_local_link(self, valor):
        valor = valor.strip()
        if not valor:
            raise serializers.ValidationError('Informe a sala física ou o link virtual.')
        return valor


class AgendarBancaSerializer(DadosAgendaSerializer):
    """P5: POST /bancas/."""

    id_tcc = serializers.IntegerField()
    ids_docentes = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)
    ids_externos = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)
