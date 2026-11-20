from django.contrib import admin

from .models import CriterioRubrica, InstrumentoAvaliacao


class CriterioInline(admin.TabularInline):
    model = CriterioRubrica
    extra = 0


@admin.register(InstrumentoAvaliacao)
class InstrumentoAvaliacaoAdmin(admin.ModelAdmin):
    list_display = ('nom_instrumento', 'ind_nivel_tcc', 'tp_modalidade', 'nr_versao', 'ind_vigente', 'ind_ativo')
    list_filter = ('ind_vigente', 'ind_ativo', 'ind_nivel_tcc', 'tp_modalidade')
    inlines = [CriterioInline]
