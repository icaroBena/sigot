from decimal import Decimal

from rest_framework import serializers

from core.exceptions import ErroDeRegra

from . import messages, services
from .models import CriterioRubrica, InstrumentoAvaliacao


class CriterioRubricaSerializer(serializers.ModelSerializer):
    vl_peso = serializers.DecimalField(
        max_digits=5, decimal_places=2,
        min_value=Decimal('0.01'), max_value=Decimal('100.00'),
    )
    vl_nota_max = serializers.DecimalField(
        max_digits=4, decimal_places=2,
        min_value=Decimal('0.01'), max_value=Decimal('10.00'),
    )

    class Meta:
        model = CriterioRubrica
        fields = ['id', 'nom_criterio', 'des_criterio', 'vl_peso', 'vl_nota_max', 'nr_ordem']
        read_only_fields = ['id', 'nr_ordem']


class InstrumentoAvaliacaoSerializer(serializers.ModelSerializer):
    criterios = CriterioRubricaSerializer(many=True)
    ts_modificacao = serializers.DateTimeField(required=False)
    soma_pesos = serializers.SerializerMethodField()
    soma_notas = serializers.SerializerMethodField()

    class Meta:
        model = InstrumentoAvaliacao
        fields = [
            'id',
            'nom_instrumento',
            'ind_nivel_tcc',
            'tp_modalidade',
            'ind_vigente',
            'nr_versao',
            'id_instrumento_origem',
            'ind_ativo',
            'ts_modificacao',
            'criterios',
            'soma_pesos',
            'soma_notas',
        ]
        read_only_fields = ['id', 'nr_versao', 'id_instrumento_origem', 'ind_ativo']

    def get_soma_pesos(self, obj):
        return str(sum((c.vl_peso for c in obj.criterios.all()), Decimal('0.00')))

    def get_soma_notas(self, obj):
        return str(sum((c.vl_nota_max for c in obj.criterios.all()), Decimal('0.00')))

    def validate_nom_instrumento(self, valor):
        valor = valor.strip()
        if not valor:
            raise serializers.ValidationError('Informe o nome do instrumento.')
        return valor

    def validate(self, dados):
        instancia = self.instance

        # RN04 / FE03
        ts_recebida = dados.pop('ts_modificacao', None)
        if instancia and (ts_recebida is None or ts_recebida != instancia.ts_modificacao):
            raise ErroDeRegra(messages.INST_M07, status_code=409)

        criterios = dados.get('criterios') or []

        # FE02
        if not criterios:
            raise ErroDeRegra(messages.INST_M06, status_code=422, campo='criterios')

        # RN01 / FE01
        if services.modo_da_escala(criterios) is None:
            raise ErroDeRegra(messages.INST_M05, status_code=422, campo='criterios')

        return dados
