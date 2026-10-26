from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ('email', 'first_name', 'last_name', 'matricula', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        ('SIGOT', {'fields': ('matricula', 'id_curso_origem')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('email', 'matricula', 'id_curso_origem')}),
    )