"""UC_009 - Avaliar Defesa e Emitir Documentação."""

import hashlib
import shutil
import tempfile
from decimal import Decimal
from pathlib import Path

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status

from avaliacao import services as aval
from avaliacao.models import CriterioRubrica
from core.emails import enviar_pendentes
from core.models import FilaEmail
from tccs.models import TrabalhoTcc, VinculoOrientacao
from tccs.tests import criar_usuario
from turmas.models import Matricula, Turma

from . import messages
from .models import BancaDefesa, DocumentoEmitido, MembroBanca, TransicaoTcc1Tcc2
from .tests import BaseBanca

MEDIA_TESTE = tempfile.mkdtemp(prefix='sigot-media-')


class CalculoRN01Tests(BaseBanca):
    def test_nota_individual_ponderada(self):
        criterios = [
            {'vl_peso': '2', 'vl_nota_max': '10', 'vl_nota': '9'},
            {'vl_peso': '1', 'vl_nota_max': '10', 'vl_nota': '6'},
        ]
        self.assertEqual(aval.nota_individual(criterios), Decimal('8.00'))  # (18+6)/3

    def test_escalas_diferentes_sao_normalizadas(self):
        criterios = [
            {'vl_peso': '1', 'vl_nota_max': '4', 'vl_nota': '4'},
            {'vl_peso': '1', 'vl_nota_max': '6', 'vl_nota': '3'},
        ]
        self.assertEqual(aval.nota_individual(criterios), Decimal('7.50'))  # (10 + 5) / 2

    def test_media_final_cenario_do_uc(self):
        self.assertEqual(aval.media_final(['9.50', '9.00', '9.25']), Decimal('9.25'))

    def test_media_final_arredonda_na_segunda_casa(self):
        self.assertEqual(aval.media_final(['7.00', '7.01', '7.01']), Decimal('7.01'))  # 7.0066...


@override_settings(MEDIA_ROOT=MEDIA_TESTE)
class BaseDefesa(BaseBanca):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TESTE, ignore_errors=True)

    def setUp(self):
        super().setUp()
        resposta = self.agendar()
        self.banca = BancaDefesa.objects.get(pk=resposta.data['banca']['id'])
        # A planilha só abre no dia da defesa: trazemos a defesa para hoje.
        BancaDefesa.objects.filter(pk=self.banca.pk).update(dt_defesa=timezone.localdate())
        self.banca.refresh_from_db()
        self.criterio = CriterioRubrica.objects.get(id_instrumento=self.instrumento)
        self.presidente = self.banca.membros.get(tp_papel_banca='ORIENTADOR')
        self.examinador = self.banca.membros.get(tp_papel_banca='EXAMINADOR_INTERNO')
        self.client.force_authenticate(None)

    def url(self, nome, membro):
        return reverse(nome, kwargs={'token': membro.token_acesso})

    def notas(self, valor):
        return {'notas': [{'id_criterio': self.criterio.pk, 'vl_nota': valor}], 'txt_parecer_avaliador': 'Bom trabalho.'}

    def submeter(self, membro, valor):
        return self.client.post(self.url('planilha-submeter', membro), self.notas(valor), format='json')

    def consolidar(self, usuario=None, **dados):
        self.client.force_authenticate(usuario or self.orientador)
        return self.client.post(reverse('banca-consolidar', kwargs={'pk': self.banca.pk}), dados, format='json')


class PlanilhaTests(BaseDefesa):
    def test_planilha_por_link_seguro_sem_login(self):
        resposta = self.client.get(self.url('planilha', self.examinador))

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['trabalho']['titulo'], 'SIGOT')
        self.assertEqual(resposta.data['criterios'][0]['vl_nota_max'], Decimal('10.00'))
        self.assertTrue(resposta.data['pode_editar'])

    def test_token_invalido(self):
        resposta = self.client.get(reverse('planilha', kwargs={'token': 'falso'}))
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

    def test_antes_do_dia_da_defesa_nao_edita(self):
        BancaDefesa.objects.filter(pk=self.banca.pk).update(dt_defesa=timezone.localdate() + timezone.timedelta(days=3))

        resposta = self.client.put(self.url('planilha-rascunho', self.examinador), self.notas('8'), format='json')
        self.assertEqual(resposta.status_code, 422)

    def test_autosave_grava_rascunho_e_marca_em_andamento(self):
        resposta = self.client.put(self.url('planilha-rascunho', self.examinador), self.notas('8,5'), format='json')

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['criterios'][0]['vl_nota'], Decimal('8.50'))
        self.assertEqual(resposta.data['nota_parcial'], Decimal('8.50'))
        self.banca.refresh_from_db()
        self.assertEqual(self.banca.status_banca, 'EM_ANDAMENTO')
        self.examinador.refresh_from_db()
        self.assertFalse(self.examinador.ind_submetido)

    def test_nota_fora_do_intervalo_msg04(self):
        for valor in ('10.01', '-1'):
            resposta = self.client.put(self.url('planilha-rascunho', self.examinador), self.notas(valor), format='json')
            self.assertEqual(resposta.status_code, 422)
            self.assertEqual(resposta.data['detail'], messages.BANCA_AVAL_MSG04)

    def test_submissao_incompleta_e_recusada(self):
        resposta = self.client.post(
            self.url('planilha-submeter', self.examinador), {'notas': []}, format='json',
        )
        self.assertEqual(resposta.status_code, 422)
        self.assertIn('Geral', resposta.data['detail'])

    def test_submissao_grava_nota_individual_e_trava(self):
        self.assertEqual(self.submeter(self.examinador, '9').status_code, status.HTTP_200_OK)

        self.examinador.refresh_from_db()
        self.assertTrue(self.examinador.ind_submetido)
        self.assertEqual(self.examinador.vl_nota_individual, Decimal('9.00'))
        self.assertEqual(self.submeter(self.examinador, '5').status_code, status.HTTP_409_CONFLICT)

    def test_rota_do_uc_para_membro_interno(self):
        self.client.force_authenticate(self.outro_docente)
        resposta = self.client.post(
            reverse('banca-avaliacao-individual', kwargs={'pk': self.banca.pk}), self.notas('7'), format='json',
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)

    def test_minha_planilha_so_para_membro(self):
        self.client.force_authenticate(self.outro_docente)
        resposta = self.client.get(reverse('banca-minha-planilha', kwargs={'pk': self.banca.pk}))
        self.assertEqual(resposta.data['token'], self.examinador.token_acesso)

        self.client.force_authenticate(self.aluno)
        resposta = self.client.get(reverse('banca-minha-planilha', kwargs={'pk': self.banca.pk}))
        self.assertEqual(resposta.status_code, status.HTTP_403_FORBIDDEN)

    def test_rascunho_marca_instrumento_em_uso_uc007(self):
        self.client.put(self.url('planilha-rascunho', self.examinador), self.notas('8'), format='json')
        self.assertTrue(aval.instrumento_em_uso(self.instrumento))


class ConsolidacaoTests(BaseDefesa):
    def test_pendente_bloqueia_com_msg03_e_nome(self):
        self.submeter(self.presidente, '9')

        resposta = self.consolidar()

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.BANCA_AVAL_MSG03.format(NOME_EXAMINADOR='Bruno'))

    def test_somente_presidente_consolida(self):
        self.submeter(self.presidente, '9')
        self.submeter(self.examinador, '9')
        self.assertEqual(self.consolidar(self.outro_docente).status_code, status.HTTP_403_FORBIDDEN)

    def test_consolida_gera_ata_declaracoes_e_emails(self):
        self.submeter(self.presidente, '9.5')
        self.submeter(self.examinador, '9')
        FilaEmail.objects.all().delete()

        resposta = self.consolidar()

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.BANCA_AVAL_MSG01)
        self.banca.refresh_from_db()
        self.assertEqual(self.banca.status_banca, 'CONCLUIDA')
        self.assertEqual(self.banca.vl_media_final, Decimal('9.25'))
        self.assertEqual(self.banca.ind_resultado, 'APROVADO')

        ata = DocumentoEmitido.objects.get(tp_documento='ATA')
        conteudo = (Path(MEDIA_TESTE) / ata.arquivo).read_bytes()
        self.assertTrue(conteudo.startswith(b'%PDF'))
        self.assertEqual(hashlib.sha256(conteudo).hexdigest(), ata.hash_sha256)
        self.assertEqual(self.banca.url_ata_pdf, ata.arquivo)
        self.assertEqual(DocumentoEmitido.objects.filter(tp_documento='DECLARACAO').count(), 2)

        # Ata para aluno + 2 membros; declarações para os 2 membros.
        self.assertEqual(FilaEmail.objects.exclude(anexo_arquivo='').count(), 5)
        enviados = enviar_pendentes()
        self.assertEqual(enviados, 5)
        anexos = [a for m in mail.outbox for a in m.attachments]
        self.assertTrue(all((a[2] if isinstance(a, tuple) else a.mimetype) == 'application/pdf' for a in anexos))

    def test_ressalvas_geram_aprovado_com_ressalvas(self):
        self.submeter(self.presidente, '8')
        self.submeter(self.examinador, '8')

        self.consolidar(txt_ressalvas='Corrigir a revisão bibliográfica.')

        self.banca.refresh_from_db()
        self.assertEqual(self.banca.ind_resultado, 'APROVADO_COM_RESSALVAS')

    def test_media_abaixo_de_7_reprova(self):
        self.submeter(self.presidente, '7')
        self.submeter(self.examinador, '6.98')

        self.consolidar()

        self.banca.refresh_from_db()
        self.assertEqual(self.banca.vl_media_final, Decimal('6.99'))
        self.assertEqual(self.banca.ind_resultado, 'REPROVADO')

    def test_nao_consolida_duas_vezes(self):
        self.submeter(self.presidente, '9')
        self.submeter(self.examinador, '9')
        self.consolidar()
        self.assertEqual(self.consolidar().status_code, status.HTTP_409_CONFLICT)

    def test_download_da_ata_respeita_permissao(self):
        self.submeter(self.presidente, '9')
        self.submeter(self.examinador, '9')
        self.consolidar()

        self.client.force_authenticate(self.aluno)
        resposta = self.client.get(reverse('banca-ata', kwargs={'pk': self.banca.pk}))
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta['Content-Type'], 'application/pdf')

        self.client.force_authenticate(self.outro_aluno)
        self.assertEqual(
            self.client.get(reverse('banca-ata', kwargs={'pk': self.banca.pk})).status_code, status.HTTP_404_NOT_FOUND,
        )

    def test_verificacao_publica_e_conferencia_do_arquivo(self):
        self.submeter(self.presidente, '9')
        self.submeter(self.examinador, '9')
        self.consolidar()
        ata = DocumentoEmitido.objects.get(tp_documento='ATA')
        self.client.force_authenticate(None)
        url = reverse('documento-verificar', kwargs={'codigo': ata.cod_verificacao.lower()})

        dados = self.client.get(url).data
        self.assertEqual(dados['resultado'], 'Aprovado')

        original = (Path(MEDIA_TESTE) / ata.arquivo).read_bytes()
        ok = self.client.post(url, {'arquivo': SimpleUploadedFile('a.pdf', original)}, format='multipart')
        self.assertTrue(ok.data['autentico'])
        falso = self.client.post(url, {'arquivo': SimpleUploadedFile('a.pdf', original + b' ')}, format='multipart')
        self.assertFalse(falso.data['autentico'])


class EncaminharTcc2Tests(BaseDefesa):
    def preparar_artigo_publicado(self, nota='9.5'):
        TrabalhoTcc.objects.filter(pk=self.tcc.pk).update(
            tp_modalidade='ARTIGO', st_artigo='PUBLICADO', txt_obs_artigo='SBES',
            url_link_artigo='https://sbc.org.br/a', cod_doi='10.1000/abc',
        )
        self.submeter(self.presidente, nota)
        self.submeter(self.examinador, nota)
        self.consolidar()
        self.client.force_authenticate(self.professor)

    def encaminhar(self):
        return self.client.post(reverse('banca-encaminhar-tcc2', kwargs={'pk': self.banca.pk}))

    def test_monografia_nao_e_elegivel(self):
        self.submeter(self.presidente, '9')
        self.submeter(self.examinador, '9')
        self.consolidar()
        self.client.force_authenticate(self.professor)

        resposta = self.encaminhar()
        self.assertEqual(resposta.status_code, 422)
        self.assertIn('Artigo Publicado', resposta.data['detail'])

    def test_encaminha_e_matricula_na_turma_de_tcc2_seguinte(self):
        destino = Turma.objects.create(
            ano_letivo=2027, periodo_letivo=1, cod_turma='SI-TCC2', id_curso=self.curso,
            id_docente_resp=self.professor, ind_nivel_tcc='TCC2',
        )
        self.preparar_artigo_publicado()

        resposta = self.encaminhar()

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.BANCA_AVAL_MSG02.format(NOTA='9,50'))
        transicao = TransicaoTcc1Tcc2.objects.get()
        self.assertEqual(transicao.status_transicao, 'MATRICULADO')
        self.assertEqual(transicao.vl_nota_reproduzida, Decimal('9.50'))
        self.assertEqual(transicao.ano_periodo_destino, '2027/1')
        novo = transicao.id_tcc_destino
        self.assertEqual(novo.id_matricula.id_turma, destino)
        self.assertEqual(novo.vinculo_ativo('ORIENTADOR').id_docente, self.orientador)

        self.assertEqual(self.encaminhar().status_code, 422)  # não encaminha duas vezes

    def test_sem_turma_de_tcc2_fica_prealocado(self):
        self.preparar_artigo_publicado()

        resposta = self.encaminhar()

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['status_transicao'], 'PREALOCADO')
        self.assertIn('pré-alocado', resposta.data['aviso'])

    def test_aprovado_com_ressalvas_nao_e_elegivel(self):
        TrabalhoTcc.objects.filter(pk=self.tcc.pk).update(
            tp_modalidade='ARTIGO', st_artigo='PUBLICADO', url_link_artigo='https://x.org', cod_doi='10.1/x',
        )
        self.submeter(self.presidente, '9')
        self.submeter(self.examinador, '9')
        self.consolidar(txt_ressalvas='Ajustes.')
        self.client.force_authenticate(self.professor)

        self.assertEqual(self.encaminhar().status_code, 422)

    def test_so_professor_da_turma_encaminha(self):
        self.preparar_artigo_publicado()
        self.client.force_authenticate(self.outro_professor)
        self.assertEqual(self.encaminhar().status_code, status.HTTP_403_FORBIDDEN)
