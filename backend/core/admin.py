from django.contrib import admin

from .models import ParametroSistema


@admin.register(ParametroSistema)
class ParametroSistemaAdmin(admin.ModelAdmin):
    list_display = ('cod_parametro', 'vlr_parametro', 'txt_descricao')
