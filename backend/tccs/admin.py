from django.contrib import admin

from .models import TrabalhoTcc, VinculoOrientacao


class VinculoInline(admin.TabularInline):
    model = VinculoOrientacao
    extra = 0


@admin.register(TrabalhoTcc)
class TrabalhoTccAdmin(admin.ModelAdmin):
    list_display = ('txt_titulo', 'id_matricula', 'tp_modalidade', 'ind_ativo')
    list_filter = ('tp_modalidade', 'ind_ativo')
    inlines = [VinculoInline]


@admin.register(VinculoOrientacao)
class VinculoOrientacaoAdmin(admin.ModelAdmin):
    list_display = (
        'id_tcc', 'id_docente', 'tp_vinculo', 'status_vinculo',
        'ind_alerta_sobrecarga', 'dt_vinculacao',
    )
    list_filter = ('tp_vinculo', 'status_vinculo', 'ind_alerta_sobrecarga')
