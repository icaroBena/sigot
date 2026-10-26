from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from core.models import Curso

PERFIS = ['ALUNO', 'ORIENTADOR', 'PROFESSOR_DISCIPLINA', 'COORDENADOR_CURSO']
CURSOS = [
    ('EC', 'Engenharia de Computação'),
    ('SI', 'Sistemas de Informação'),
    ('LC', 'Licenciatura em Computação'),
]


class Command(BaseCommand):
    help = 'Cria os perfis (grupos) e os cursos iniciais'

    def handle(self, *args, **options):
        for nome in PERFIS:
            Group.objects.get_or_create(name=nome)
        for sigla, nome in CURSOS:
            Curso.objects.get_or_create(sigla=sigla, defaults={'nome': nome})
        self.stdout.write(self.style.SUCCESS('Perfis e cursos criados.'))