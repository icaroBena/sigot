from django.contrib import admin

from .models import MuralPublicacao


@admin.register(MuralPublicacao)
class MuralPublicacaoAdmin(admin.ModelAdmin):
    list_display = ('id_tcc', 'ind_publicado', 'dt_publicacao')
    list_filter = ('ind_publicado',)
