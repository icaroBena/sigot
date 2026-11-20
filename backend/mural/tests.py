"""UC_011 - Mural Digital de TCC2."""

import io
import shutil
import tempfile
from datetime import date, time
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image
from rest_framework import status

from avaliacao.models import InstrumentoAvaliacao
from bancas.models import BancaDefesa
from tccs.models import TrabalhoTcc, VinculoOrientacao
from tccs.tests import BaseTcc
from turmas.models import Turma

from . import services
from .models import MuralPublicacao

MEDIA_TESTE = tempfile.mkdtemp(prefix='sigot-mural-')


def imagem(nome='foto.jpg', formato='JPEG', exif=False):
    buffer = io.BytesIO()
    img = Image.new('RGB', (40, 30), 'teal')
    if exif:
        dados = Image.Exif()
        dados[0x010F] = 'CameraTeste'  # Make
        img.save(buffer, formato, exif=dados)
    else:
        img.save(buffer, formato)
    return SimpleUploadedFile(nome, buffer.getvalue(), content_type=f'image/{formato.lower()}')


@override_settings(MEDIA_ROOT=MEDIA_TESTE)
class MuralTests(BaseTcc):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TESTE, ignore_errors=True)

    def setUp(self):
        # A turma de BaseTcc é TCC1; o mural exige TCC2 (RN01).
        Turma.objects.filter(pk=self.turma.pk).update(ind_nivel_tcc='TCC2')
        self.tcc = TrabalhoTcc.objects.create(
            id_matricula=self.matricula, txt_titulo='SIGOT', txt_area_interesse='ES',
            tp_modalidade='ARTIGO', st_artigo='PUBLICADO', cod_doi='10.1000/xyz',
            url_link_artigo='https://x.org', txt_resumo='Resumo do UC_003.',
        )
        VinculoOrientacao.objects.create(id_tcc=self.tcc, id_docente=self.orientador, tp_vinculo='ORIENTADOR')
        instrumento = InstrumentoAvaliacao.objects.create(
            nom_instrumento='R', ind_nivel_tcc='AMBOS', tp_modalidade='AMBAS', ind_vigente=True,
        )
        self.banca = BancaDefesa.objects.create(
            id_tcc=self.tcc, id_instrumento_aval=instrumento, dt_defesa=date(2026, 11, 10),
            hr_inicio=time(14), hr_fim=time(16), txt_local_link='S',
            status_banca='CONCLUIDA', ind_resultado='APROVADO', vl_media_final=Decimal('9'),
        )
        self.client.force_authenticate(self.aluno)

    def publicar(self, **extra):
        dados = {'txt_resumo_mural': 'Resumo para a TV.', 'foto': imagem(), 'banner': imagem('b.png', 'PNG')}
        dados.update(extra)
        return self.client.post(reverse('mural-minha-publicacao'), dados, format='multipart')

    def test_prefill_com_dados_do_uc003(self):
        dados = self.client.get(reverse('mural-minha-publicacao')).data
        self.assertEqual(dados['titulo'], 'SIGOT')
        self.assertEqual(dados['orientador'], 'Ana')
        self.assertEqual(dados['txt_resumo_mural'], 'Resumo do UC_003.')

    def test_publica_msg01_e_aparece_no_mural_publico(self):
        resposta = self.publicar()

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], services.MSG01)

        self.client.force_authenticate(None)
        cards = self.client.get(reverse('mural-trabalhos')).data
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]['orientador'], 'Ana')
        self.assertEqual(cards[0]['link_artigo'], 'https://doi.org/10.1000/xyz')

        foto = self.client.get(cards[0]['url_foto'])
        self.assertEqual(foto.status_code, status.HTTP_200_OK)
        qr = self.client.get(cards[0]['url_qr'])
        self.assertIn(b'<svg', qr.content)

    def test_aluno_de_tcc1_recebe_403_msg02(self):
        Turma.objects.filter(pk=self.turma.pk).update(ind_nivel_tcc='TCC1')

        resposta = self.publicar()
        self.assertEqual(resposta.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(resposta.data['detail'], services.MSG02)

    def test_reprovado_nao_publica(self):
        BancaDefesa.objects.filter(pk=self.banca.pk).update(ind_resultado='REPROVADO')
        self.assertEqual(self.publicar().status_code, status.HTTP_403_FORBIDDEN)

    def test_aprovado_com_ressalvas_publica_decisao_8(self):
        BancaDefesa.objects.filter(pk=self.banca.pk).update(ind_resultado='APROVADO_COM_RESSALVAS')
        self.assertEqual(self.publicar().status_code, status.HTTP_200_OK)

    def test_formato_invalido_msg03(self):
        gif = io.BytesIO()
        Image.new('RGB', (5, 5)).save(gif, 'GIF')
        resposta = self.publicar(foto=SimpleUploadedFile('a.gif', gif.getvalue(), content_type='image/gif'))

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(resposta.data['detail'], services.MSG03)
        self.assertFalse(MuralPublicacao.objects.exists())

    def test_arquivo_falso_com_extensao_jpg_msg03(self):
        resposta = self.publicar(foto=SimpleUploadedFile('a.jpg', b'nao e imagem', content_type='image/jpeg'))
        self.assertEqual(resposta.data['detail'], services.MSG03)

    @override_settings(MEDIA_ROOT=MEDIA_TESTE)
    def test_maior_que_5mb_msg03(self):
        grande = SimpleUploadedFile('g.jpg', b'0' * (5 * 1024 * 1024 + 1), content_type='image/jpeg')
        self.assertEqual(self.publicar(foto=grande).data['detail'], services.MSG03)

    def test_metadados_da_foto_sao_removidos(self):
        self.publicar(foto=imagem(exif=True))
        caminho = MuralPublicacao.objects.get().url_foto_aluno
        with Image.open(f'{MEDIA_TESTE}/{caminho}') as gravada:
            self.assertEqual(len(gravada.getexif()), 0)

    def test_atualizacao_sem_reenviar_imagens(self):
        self.publicar()
        resposta = self.client.post(
            reverse('mural-minha-publicacao'), {'txt_resumo_mural': 'Novo resumo'}, format='multipart',
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(MuralPublicacao.objects.get().txt_resumo_mural, 'Novo resumo')

    def test_professor_oculta_e_some_do_mural(self):
        publicacao_id = self.publicar().data['publicacao']['id']
        self.client.force_authenticate(self.professor)

        self.client.post(reverse('mural-moderar', kwargs={'pk': publicacao_id}), {'ind_publicado': False}, format='json')

        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(reverse('mural-trabalhos')).data, [])
        self.assertEqual(
            self.client.get(reverse('mural-arquivo', kwargs={'pk': publicacao_id, 'tipo': 'foto'})).status_code, 404,
        )

    def test_filtro_por_periodo(self):
        self.publicar()
        self.client.force_authenticate(None)
        self.assertEqual(len(self.client.get(reverse('mural-trabalhos'), {'periodo': '2026/2'}).data), 1)
        self.assertEqual(self.client.get(reverse('mural-trabalhos'), {'periodo': '2025/1'}).data, [])
