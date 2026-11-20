
import time

from django.core.management.base import BaseCommand

from core.emails import enviar_pendentes


class Command(BaseCommand):
    help = 'Envia os e-mails pendentes da fila.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--loop',
            action='store_true',
            help='Verifica a fila a cada 10 segundos.',
        )

    def handle(self, *args, **opcoes):
        while True:
            enviados = enviar_pendentes()

            if enviados:
                self.stdout.write(
                    f'{enviados} e-mail(s) enviado(s).'
                )

            if not opcoes['loop']:
                break

            time.sleep(10)
