from django.db import migrations


def criar_parametro(apps, schema_editor):
    ParametroSistema = apps.get_model('core', 'ParametroSistema')
    ParametroSistema.objects.get_or_create(
        cod_parametro='LIMITE_IDEAL_ORIENTANDOS',
        defaults={
            'vlr_parametro': '10',
            'txt_descricao': (
                'UC_004 RN01: limite ideal de orientandos ativos por '
                'docente no período (gera alerta, nunca bloqueia).'
            ),
        },
    )


def remover_parametro(apps, schema_editor):
    ParametroSistema = apps.get_model('core', 'ParametroSistema')
    ParametroSistema.objects.filter(
        cod_parametro='LIMITE_IDEAL_ORIENTANDOS'
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0004_parametrosistema'),
    ]

    operations = [
        migrations.RunPython(criar_parametro, remover_parametro),
    ]
