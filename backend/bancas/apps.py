from django.apps import AppConfig


class BancasConfig(AppConfig):
    name = 'bancas'

    def ready(self):
        from . import signals  # noqa: F401  (registra os sinais do UC_008)
