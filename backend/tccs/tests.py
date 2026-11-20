from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from core.models import Curso, FilaEmail, ParametroSistema
from turmas.models import Matricula, Turma
from usuarios import messages as msg_usuarios
from usuarios.models import DocenteAreaInteresse, PerfilDocente, Usuario

from . import messages
from .models import TrabalhoTcc, VinculoOrientacao


def criar_usuario(email, grupo, **extra):
    usuario = Usuario.objects.create_user(
        username=email, email=email, password='senha12345', **extra,
    )
    usuario.groups.add(Group.objects.get_or_create(name=grupo)[0])
    return usuario


def criar_docente(email, nome, areas=(), lattes='1234567890123456'):
    docente = criar_usuario(email, 'ORIENTADOR', first_name=nome)
    PerfilDocente.objects.create(
        id_docente=docente,
        titulacao='Doutor',
        url_lattes=f'https://lattes.cnpq.br/{lattes}' if lattes else '',
    )
    for area in areas:
        DocenteAreaInteresse.objects.create(id_docente=docente, nom_area_tag=area)
    return docente


class BaseTcc(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.curso = Curso.objects.create(sigla='SI', nome='Sistemas de Informação')

        cls.professor = criar_usuario('prof@uea.edu.br', 'PROFESSOR_DISCIPLINA', first_name='Paula')
        cls.outro_professor = criar_usuario('prof2@uea.edu.br', 'PROFESSOR_DISCIPLINA')

        cls.orientador = criar_docente('ori@uea.edu.br', 'Ana', areas=['Engenharia de Software'])
        cls.outro_docente = criar_docente('ori2@uea.edu.br', 'Bruno', areas=['Redes de Computadores'])
        cls.sem_lattes = criar_docente('ori3@uea.edu.br', 'Carla', lattes='')

        cls.turma = Turma.objects.create(
            ano_letivo=2026, periodo_letivo=2, cod_turma='SI-TCC1',
            id_curso=cls.curso, id_docente_resp=cls.professor, ind_nivel_tcc='TCC1',
        )

        cls.aluno = criar_usuario('aluno@uea.edu.br', 'ALUNO', first_name='Davi', id_curso_origem=cls.curso)
        cls.matricula = Matricula.objects.create(
            id_turma=cls.turma, id_aluno=cls.aluno,
            id_curso_origem_aluno=cls.curso, tp_ingresso='CODIGO_ACESSO',
        )

        cls.outro_aluno = criar_usuario('aluno2@uea.edu.br', 'ALUNO', id_curso_origem=cls.curso)

    def dados(self, **extra):
        base = {
            'txt_titulo': 'SIGOT: governança de TCC',
            'txt_subtitulo': '',
            'txt_area_interesse': 'Engenharia de Software',
            'tp_modalidade': 'MONOGRAFIA',
            'id_orientador': self.orientador.pk,
        }
        base.update(extra)
        return base

    def cadastrar(self, **extra):
        self.client.force_authenticate(self.aluno)
        return self.client.post(reverse('tcc-list-create'), self.dados(**extra), format='json')


class ManterPropostaTccTests(BaseTcc):
    """UC_003 + integração com o UC_004 (RN05)."""

    def test_cadastra_tcc_vincula_orientador_e_enfileira_email(self):
        resposta = self.cadastrar()

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['mensagem'], messages.TCC_M01)
        self.assertIsNone(resposta.data['alerta_sobrecarga'])

        tcc = resposta.data['tcc']
        self.assertEqual(tcc['nivel_tcc'], 'TCC1')  # RN01: herdado da turma
        self.assertEqual(tcc['orientador']['id'], self.orientador.pk)

        vinculo = VinculoOrientacao.objects.get()
        self.assertEqual(vinculo.tp_vinculo, 'ORIENTADOR')
        self.assertEqual(vinculo.status_vinculo, 'ATIVO')
        self.assertFalse(vinculo.ind_alerta_sobrecarga)

        email = FilaEmail.objects.get()
        self.assertEqual(email.destinatario, self.orientador.email)
        self.assertIn('SIGOT: governança de TCC', email.corpo_html)

    def test_nivel_enviado_pelo_aluno_e_ignorado(self):
        resposta = self.cadastrar(nivel_tcc='TCC2')
        self.assertEqual(resposta.data['tcc']['nivel_tcc'], 'TCC1')

    def test_artigo_sem_classificacao_e_recusado(self):
        resposta = self.cadastrar(tp_modalidade='ARTIGO')

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('st_artigo', resposta.data)

    def test_artigo_publicado_sem_metadados_retorna_m05(self):
        resposta = self.cadastrar(
            tp_modalidade='ARTIGO', st_artigo='PUBLICADO',
            txt_obs_artigo='', url_link_artigo='nao-e-url', cod_doi='123',
        )

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        for campo in ('txt_obs_artigo', 'url_link_artigo', 'cod_doi'):
            self.assertEqual(resposta.data[campo][0], messages.TCC_M05)
        self.assertFalse(TrabalhoTcc.objects.exists())

    def test_artigo_publicado_valido(self):
        resposta = self.cadastrar(
            tp_modalidade='ARTIGO', st_artigo='PUBLICADO',
            txt_obs_artigo='SBES 2026',
            url_link_artigo='https://sol.sbc.org.br/artigo',
            cod_doi='10.5753/sbes.2026.123',
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

    def test_orientador_igual_coorientador_retorna_m06(self):
        resposta = self.cadastrar(id_coorientador=self.orientador.pk)

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(resposta.data['id_coorientador'][0], messages.TCC_M06)

    def test_orientador_sem_lattes_retorna_422_msg05(self):
        resposta = self.cadastrar(id_orientador=self.sem_lattes.pk)

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.VINC_MSG05)
        self.assertFalse(TrabalhoTcc.objects.exists())  # rollback

    def test_orientador_inativo_retorna_msg05(self):
        self.outro_docente.is_active = False
        self.outro_docente.save()

        resposta = self.cadastrar(id_orientador=self.outro_docente.pk)

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.VINC_MSG05)

    def test_segundo_tcc_na_mesma_matricula_retorna_409(self):
        self.cadastrar()
        resposta = self.cadastrar()
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)

    def test_aluno_sem_matricula_nao_cadastra(self):
        self.client.force_authenticate(self.outro_aluno)
        resposta = self.client.post(reverse('tcc-list-create'), self.dados(), format='json')

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.M_SEM_MATRICULA)

    def test_meu_tcc_mostra_nivel_herdado(self):
        self.client.force_authenticate(self.aluno)
        resposta = self.client.get(reverse('tcc-meu'))

        self.assertEqual(resposta.data['matricula']['nivel_tcc'], 'TCC1')
        self.assertIsNone(resposta.data['tcc'])

    def test_altera_tcc_com_m02_e_inclui_coorientador(self):
        tcc = self.cadastrar().data['tcc']

        resposta = self.client.put(
            reverse('tcc-detail', kwargs={'pk': tcc['id']}),
            self.dados(
                txt_titulo='Novo título',
                id_coorientador=self.outro_docente.pk,
                ts_modificacao=tcc['ts_modificacao'],
            ),
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.TCC_M02)
        self.assertEqual(resposta.data['tcc']['txt_titulo'], 'Novo título')
        self.assertEqual(resposta.data['tcc']['coorientador']['id'], self.outro_docente.pk)
        # Orientador não muda pelo PUT.
        self.assertEqual(resposta.data['tcc']['orientador']['id'], self.orientador.pk)

    def test_alteracao_com_timestamp_antigo_retorna_409_m07(self):
        tcc = self.cadastrar().data['tcc']
        TrabalhoTcc.objects.get(pk=tcc['id']).save()  # outra sessão

        resposta = self.client.put(
            reverse('tcc-detail', kwargs={'pk': tcc['id']}),
            self.dados(ts_modificacao=tcc['ts_modificacao']),
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(resposta.data['detail'], messages.TCC_M07)

    def test_outro_aluno_nao_ve_o_tcc(self):
        tcc = self.cadastrar().data['tcc']
        self.client.force_authenticate(self.outro_aluno)

        resposta = self.client.get(reverse('tcc-detail', kwargs={'pk': tcc['id']}))
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

    def test_orientador_e_professor_veem_o_tcc(self):
        tcc = self.cadastrar().data['tcc']

        for usuario in (self.orientador, self.professor):
            self.client.force_authenticate(usuario)
            resposta = self.client.get(reverse('tcc-detail', kwargs={'pk': tcc['id']}))
            self.assertEqual(resposta.status_code, status.HTTP_200_OK)

    def test_cancela_tcc_com_m04_e_encerra_vinculos(self):
        tcc = self.cadastrar().data['tcc']

        resposta = self.client.post(reverse('tcc-cancelar', kwargs={'pk': tcc['id']}))

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.TCC_M04)
        self.assertFalse(TrabalhoTcc.objects.get(pk=tcc['id']).ind_ativo)
        self.assertFalse(VinculoOrientacao.objects.filter(status_vinculo='ATIVO').exists())

        # Depois de cancelar, pode cadastrar outra proposta.
        self.assertEqual(self.cadastrar().status_code, status.HTTP_201_CREATED)


class VincularOrientadorTests(BaseTcc):
    """UC_004: carga docente, alerta flexível e substituição."""

    def test_docente_no_limite_gera_alerta_sem_bloquear(self):
        ParametroSistema.objects.update_or_create(
            cod_parametro='LIMITE_IDEAL_ORIENTANDOS', defaults={'vlr_parametro': '1'},
        )
        # O orientador já tem 1 orientando no mesmo período.
        aluno2 = criar_usuario('aluno3@uea.edu.br', 'ALUNO', id_curso_origem=self.curso)
        mat2 = Matricula.objects.create(
            id_turma=self.turma, id_aluno=aluno2,
            id_curso_origem_aluno=self.curso, tp_ingresso='CODIGO_ACESSO',
        )
        tcc2 = TrabalhoTcc.objects.create(
            id_matricula=mat2, txt_titulo='T2', txt_area_interesse='X', tp_modalidade='MONOGRAFIA',
        )
        VinculoOrientacao.objects.create(id_tcc=tcc2, id_docente=self.orientador, tp_vinculo='ORIENTADOR')

        resposta = self.cadastrar()

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)  # RN01: nunca bloqueia
        self.assertEqual(
            resposta.data['alerta_sobrecarga'],
            messages.VINC_MSG02.format(LIMITE=1),
        )
        vinculo = VinculoOrientacao.objects.get(id_tcc_id=resposta.data['tcc']['id'])
        self.assertTrue(vinculo.ind_alerta_sobrecarga)

    def test_orientadores_ativos_com_carga_e_ranking_por_area(self):
        self.cadastrar()  # Ana passa a ter 1 orientando

        self.client.force_authenticate(self.outro_aluno)
        resposta = self.client.get(
            reverse('docentes-orientadores-ativos'),
            {'area': 'Redes de Computadores', 'id_turma': self.turma.pk},
        )

        nomes = [d['nome'] for d in resposta.data]
        self.assertEqual(nomes[0], 'Bruno')  # tag em comum vem primeiro
        self.assertNotIn('Carla', nomes)  # sem Lattes não aparece

        ana = next(d for d in resposta.data if d['nome'] == 'Ana')
        self.assertEqual(ana['qtd_orientandos'], 1)
        self.assertEqual(ana['limite'], 10)
        self.assertFalse(ana['acima_limite'])

    def test_professor_substitui_orientador_com_msg03(self):
        tcc = self.cadastrar().data['tcc']
        FilaEmail.objects.all().delete()

        self.client.force_authenticate(self.professor)
        resposta = self.client.post(
            reverse('tcc-substituir-orientador', kwargs={'pk': tcc['id']}),
            {'id_docente': self.outro_docente.pk, 'txt_motivo_troca': 'Afastamento do docente.'},
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.VINC_MSG03)

        antigo = VinculoOrientacao.objects.get(id_docente=self.orientador)
        self.assertEqual(antigo.status_vinculo, 'SUBSTITUIDO')
        self.assertEqual(antigo.txt_motivo_troca, 'Afastamento do docente.')
        self.assertTrue(
            VinculoOrientacao.objects.filter(
                id_docente=self.outro_docente, status_vinculo='ATIVO',
            ).exists()
        )
        # E-mail ao orientador anterior e ao novo.
        self.assertEqual(
            set(FilaEmail.objects.values_list('destinatario', flat=True)),
            {self.orientador.email, self.outro_docente.email},
        )

    def test_substituicao_exige_motivo(self):
        tcc = self.cadastrar().data['tcc']
        self.client.force_authenticate(self.professor)

        resposta = self.client.post(
            reverse('tcc-substituir-orientador', kwargs={'pk': tcc['id']}),
            {'id_docente': self.outro_docente.pk, 'txt_motivo_troca': ''},
            format='json',
        )
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_professor_de_outra_turma_nao_substitui(self):
        tcc = self.cadastrar().data['tcc']
        self.client.force_authenticate(self.outro_professor)

        resposta = self.client.post(
            reverse('tcc-substituir-orientador', kwargs={'pk': tcc['id']}),
            {'id_docente': self.outro_docente.pk, 'txt_motivo_troca': 'Motivo qualquer'},
            format='json',
        )
        self.assertEqual(resposta.status_code, status.HTTP_403_FORBIDDEN)

    def test_aluno_nao_substitui_orientador(self):
        tcc = self.cadastrar().data['tcc']

        resposta = self.client.post(
            reverse('tcc-substituir-orientador', kwargs={'pk': tcc['id']}),
            {'id_docente': self.outro_docente.pk, 'txt_motivo_troca': 'Quero trocar'},
            format='json',
        )
        self.assertEqual(resposta.status_code, status.HTTP_403_FORBIDDEN)


class PerfilDocenteTests(APITestCase):
    """UC_005 P1-P6 (sem importação do Lattes: decisão de escopo 4)."""

    def setUp(self):
        self.docente = criar_usuario('doc@uea.edu.br', 'ORIENTADOR')
        self.client.force_authenticate(self.docente)
        self.url = reverse('docente-perfil')

    def test_salva_perfil_normaliza_lattes_e_tags(self):
        resposta = self.client.put(self.url, {
            'titulacao': 'Mestre',
            'url_lattes': 'http://lattes.cnpq.br/1234567890123456',
            'txt_linhas_pesquisa': '',
            'areas': ['Inteligência Artificial', ' inteligência artificial ', 'Governança de TI'],
        }, format='json')

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], msg_usuarios.PERFIL_MSG01)
        self.assertEqual(resposta.data['perfil']['url_lattes'], 'https://lattes.cnpq.br/1234567890123456')
        self.assertEqual(
            sorted(resposta.data['perfil']['areas']),
            ['Governança de TI', 'Inteligência Artificial'],
        )

    def test_sem_area_e_sem_linha_retorna_msg03(self):
        resposta = self.client.put(self.url, {
            'url_lattes': '1234567890123456', 'txt_linhas_pesquisa': '', 'areas': [],
        }, format='json')

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(resposta.data['areas'][0], msg_usuarios.PERFIL_MSG03)

    def test_lattes_invalido(self):
        resposta = self.client.put(self.url, {
            'url_lattes': 'https://exemplo.com/123', 'areas': ['IA'],
        }, format='json')

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('url_lattes', resposta.data)

    def test_aluno_nao_acessa_perfil_docente(self):
        aluno = criar_usuario('a@uea.edu.br', 'ALUNO')
        self.client.force_authenticate(aluno)
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_403_FORBIDDEN)
