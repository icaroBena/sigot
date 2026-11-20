from django.contrib import admin

from .models import AtaReuniao


@admin.register(AtaReuniao)
class AtaReuniaoAdmin(admin.ModelAdmin):
    list_display = ('id_tcc', 'dt_reuniao', 'status_ata', 'ts_registro', 'dt_validacao_orientador')
    list_filter = ('status_ata',)
