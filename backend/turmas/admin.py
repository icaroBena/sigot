
from django.contrib import admin

from .models import Turma, Matricula


class MatriculaInline(admin.TabularInline):
    model = Matricula
    extra = 0

    readonly_fields = (
        'dt_matricula',
    )

    autocomplete_fields = (
        'id_aluno',
    )


@admin.register(Turma)
class TurmaAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'cod_turma',
        'ano_letivo',
        'periodo_letivo',
        'id_curso',
        'id_docente_resp',
        'ind_nivel_tcc',
        'cod_acesso_classroom',
        'ind_ativo',
    )

    list_filter = (
        'ano_letivo',
        'periodo_letivo',
        'ind_nivel_tcc',
        'ind_ativo',
        'id_curso',
    )

    search_fields = (
        'cod_turma',
        'cod_acesso_classroom',
        'id_curso__nome',
        'id_curso__sigla',
        'id_docente_resp__email',
    )

    readonly_fields = (
        'cod_acesso_classroom',
        'ts_modificacao',
    )

    inlines = [MatriculaInline]


@admin.register(Matricula)
class MatriculaAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'id_aluno',
        'id_turma',
        'tp_ingresso',
        'status_matricula',
        'dt_matricula',
    )

    search_fields = (
        'id_aluno__email',
        'id_aluno__first_name',
        'id_aluno__last_name',
        'id_turma__cod_turma',
        'id_turma__cod_acesso_classroom',
    )

    list_filter = (
        'status_matricula',
        'tp_ingresso',
        'id_turma__ano_letivo',
        'id_turma__periodo_letivo',
    )

    readonly_fields = (
        'dt_matricula',
    )
