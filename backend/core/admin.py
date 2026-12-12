
from django.contrib import admin

from .models import Curso, ParametroSistema


@admin.register(Curso)
class CursoAdmin(admin.ModelAdmin):
    list_display = ('sigla', 'nome', 'ind_ativo', 'ts_modificacao')
    search_fields = ('sigla', 'nome')
    list_filter = ('ind_ativo',)


@admin.register(ParametroSistema)
class ParametroSistemaAdmin(admin.ModelAdmin):
    list_display = ('cod_parametro', 'vlr_parametro', 'txt_descricao')
    search_fields = ('cod_parametro', 'txt_descricao')
