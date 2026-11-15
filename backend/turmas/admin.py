
from django.contrib import admin

from .models import Turma, InscricaoTurma


class InscricaoTurmaInline(admin.TabularInline):
    model = InscricaoTurma
    extra = 0
    readonly_fields = ('data_ingresso',)


@admin.register(Turma)
class TurmaAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'codigo_acesso',
        'curso',
        'professor_disciplina',
        'periodo_letivo',
        'nivel',
        'ind_ativo',
    )

    list_filter = (
        'nivel',
        'periodo_letivo',
        'ind_ativo',
        'curso',
    )

    search_fields = (
        'codigo_acesso',
        'curso__nome',
        'curso__sigla',
        'professor_disciplina__email',
    )

    readonly_fields = ('codigo_acesso',)

    inlines = [InscricaoTurmaInline]


@admin.register(InscricaoTurma)
class InscricaoTurmaAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'aluno',
        'turma',
        'data_ingresso',
    )

    search_fields = (
        'aluno__email',
        'turma__codigo_acesso',
    )

    list_filter = ('turma__nivel', 'turma__periodo_letivo')
    readonly_fields = ('data_ingresso',)
