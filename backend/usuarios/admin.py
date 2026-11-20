from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import DocenteAreaInteresse, PerfilDocente, Usuario


class AreaInteresseInline(admin.TabularInline):
    model = DocenteAreaInteresse
    extra = 0


@admin.register(PerfilDocente)
class PerfilDocenteAdmin(admin.ModelAdmin):
    list_display = ('id_docente', 'titulacao', 'url_lattes', 'dt_atualizacao')


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ('email', 'first_name', 'last_name', 'matricula', 'is_active')
    inlines = [AreaInteresseInline]
    fieldsets = UserAdmin.fieldsets + (
        ('SIGOT', {'fields': ('matricula', 'id_curso_origem')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('email', 'matricula', 'id_curso_origem')}),
    )