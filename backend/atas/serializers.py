from rest_framework import serializers

from . import messages
from .models import AtaReuniao


class AtaReuniaoSerializer(serializers.ModelSerializer):
    txt_pauta_resumo = serializers.CharField(
        min_length=20,
        max_length=2000,
        error_messages={
            'required': messages.M_PAUTA_CURTA,
            'blank': messages.M_PAUTA_CURTA,
            'min_length': messages.M_PAUTA_CURTA,
        },
    )
    txt_proximos_passos = serializers.CharField(
        max_length=1000,
        error_messages={
            'required': messages.M_PROXIMOS_PASSOS,
            'blank': messages.M_PROXIMOS_PASSOS,
        },
    )

    class Meta:
        model = AtaReuniao
        fields = [
            'id',
            'id_tcc',
            'dt_reuniao',
            'txt_pauta_resumo',
            'txt_proximos_passos',
            'status_ata',
            'txt_obs_devolucao',
            'ts_registro',
            'dt_validacao_orientador',
        ]
        read_only_fields = [
            'id',
            'id_tcc',
            'status_ata',
            'txt_obs_devolucao',
            'ts_registro',
            'dt_validacao_orientador',
        ]

    def validate_txt_pauta_resumo(self, valor):
        valor = valor.strip()
        if len(valor) < 20:
            raise serializers.ValidationError(messages.M_PAUTA_CURTA)
        return valor

    def validate_txt_proximos_passos(self, valor):
        valor = valor.strip()
        if not valor:
            raise serializers.ValidationError(messages.M_PROXIMOS_PASSOS)
        return valor


class DevolverAtaSerializer(serializers.Serializer):
    txt_obs_devolucao = serializers.CharField(
        max_length=500,
        error_messages={
            'required': messages.M_OBS_DEVOLUCAO,
            'blank': messages.M_OBS_DEVOLUCAO,
        },
    )
