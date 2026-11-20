from django.contrib import admin

from .models import AvaliadorExterno, BancaDefesa, MembroBanca


class MembroInline(admin.TabularInline):
    model = MembroBanca
    extra = 0
    readonly_fields = ('token_acesso',)


@admin.register(BancaDefesa)
class BancaDefesaAdmin(admin.ModelAdmin):
    list_display = ('id_tcc', 'dt_defesa', 'hr_inicio', 'hr_fim', 'status_banca')
    list_filter = ('status_banca',)
    inlines = [MembroInline]


@admin.register(AvaliadorExterno)
class AvaliadorExternoAdmin(admin.ModelAdmin):
    list_display = ('nom_completo', 'email_externo', 'titulacao', 'instituicao_origem')
    search_fields = ('nom_completo', 'email_externo')
