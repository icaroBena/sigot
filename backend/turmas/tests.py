from unittest import mock

from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from core.models import Auditoria, Curso, FilaEmail
from usuarios.models import Usuario

from . import messages
from .models import Matricula, Turma


class ManterTurmasTests(APITestCase):
    """UC_001: cadastro, consulta, alteração e inativação de turmas."""

    @classmethod
    def setUpTestData(cls):
        cls.grupo_prof, _ = Group.objects.get_or_create(name='PROFESSOR_DISCIPLINA')
        grupo_aluno, _ = Group.objects.get_or_create(name='ALUNO')

        cls.curso = Curso.objects.create(sigla='EC', nome='Engenharia de Computação')
        cls.outro_curso = Curso.objects.create(sigla='SI', nome='Sistemas de Informação')

        cls.professor = Usuario.objects.create_user(
            username='prof1@uea.edu.br', email='prof1@uea.edu.br', password='senha12345',
        )
        cls.professor.groups.add(cls.grupo_prof)

        cls.aluno = Usuario.objects.create_user(
            username='aluno1@uea.edu.br', email='aluno1@uea.edu.br', password='senha12345',
            id_curso_origem=cls.curso,
        )
        cls.aluno.groups.add(grupo_aluno)

    def setUp(self):
        self.client.force_authenticate(self.professor)
        self.url_lista = reverse('turma-list-create')

    def dados(self, **extra):
        base = {
            'ano_letivo': 2026,
            'periodo_letivo': 2,
            'cod_turma': 'ec-tcc1',
            'id_curso': self.curso.pk,
            'id_docente_resp': self.professor.pk,
            'ind_nivel_tcc': 'TCC1',
        }
        base.update(extra)
        return base

    def criar_turma(self, **extra):
        dados = self.dados(**extra)
        dados['id_curso'] = Curso.objects.get(pk=dados['id_curso'])
        dados['id_docente_resp'] = self.professor
        dados['cod_turma'] = dados['cod_turma'].upper()
        return Turma.objects.create(**dados)

    # FA1 ----------------------------------------------------------
    def test_cadastra_turma_com_m01_e_codigo_de_acesso(self):
        resposta = self.client.post(self.url_lista, self.dados(), format='json')

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['mensagem'], messages.TURMA_M01)

        turma = resposta.data['turma']
        self.assertEqual(turma['cod_turma'], 'EC-TCC1')
        self.assertRegex(turma['cod_acesso_classroom'], r'^[A-Z0-9]{4}-[A-Z0-9]{4}$')
        self.assertTrue(turma['ind_ativo'])
        self.assertTrue(Auditoria.objects.filter(acao='CRIACAO', entidade='TURMA').exists())

    def test_turma_duplicada_retorna_409_m05(self):
        self.criar_turma()

        resposta = self.client.post(self.url_lista, self.dados(), format='json')

        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(resposta.data['detail'], messages.TURMA_M05)
        self.assertEqual(resposta.data['campo'], 'cod_turma')

    def test_mesmo_codigo_em_outro_periodo_e_permitido(self):
        self.criar_turma()

        resposta = self.client.post(
            self.url_lista, self.dados(periodo_letivo=1), format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

    def test_aluno_nao_cadastra_turma(self):
        self.client.force_authenticate(self.aluno)

        resposta = self.client.post(self.url_lista, self.dados(), format='json')

        self.assertEqual(resposta.status_code, status.HTTP_403_FORBIDDEN)

    # Fluxo principal ------------------------------------------------
    def test_lista_com_filtros(self):
        self.criar_turma(cod_turma='A1', ind_nivel_tcc='TCC1')
        self.criar_turma(cod_turma='A2', ind_nivel_tcc='TCC2')
        self.criar_turma(cod_turma='A3', id_curso=self.outro_curso.pk)

        resposta = self.client.get(self.url_lista, {'ind_nivel_tcc': 'TCC2'})
        self.assertEqual([t['cod_turma'] for t in resposta.data['results']], ['A2'])

        resposta = self.client.get(self.url_lista, {'id_curso': self.outro_curso.pk})
        self.assertEqual([t['cod_turma'] for t in resposta.data['results']], ['A3'])

    # FA2 ----------------------------------------------------------
    def test_altera_turma_com_m02(self):
        turma = self.criar_turma()
        url = reverse('turma-detail', kwargs={'pk': turma.pk})

        resposta = self.client.put(
            url,
            self.dados(cod_turma='EC-NOVA', ts_modificacao=turma.ts_modificacao.isoformat()),
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.TURMA_M02)
        turma.refresh_from_db()
        self.assertEqual(turma.cod_turma, 'EC-NOVA')

    def test_alteracao_com_timestamp_antigo_retorna_409_m08(self):
        turma = self.criar_turma()
        ts_antigo = turma.ts_modificacao.isoformat()
        turma.cod_turma = 'OUTRA'
        turma.save()  # outra sessão alterou

        resposta = self.client.put(
            reverse('turma-detail', kwargs={'pk': turma.pk}),
            self.dados(ts_modificacao=ts_antigo),
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(resposta.data['detail'], messages.TURMA_M08)

    def test_nivel_bloqueado_com_aluno_matriculado_retorna_422_m06(self):
        turma = self.criar_turma()
        Matricula.objects.create(
            id_turma=turma, id_aluno=self.aluno,
            id_curso_origem_aluno=self.curso, tp_ingresso='CODIGO_ACESSO',
        )

        resposta = self.client.put(
            reverse('turma-detail', kwargs={'pk': turma.pk}),
            self.dados(ind_nivel_tcc='TCC2', ts_modificacao=turma.ts_modificacao.isoformat()),
            format='json',
        )

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.TURMA_M06)

    # Período letivo (usado pela RN01 do UC_006) -------------------
    def test_periodo_letivo_exige_as_duas_datas(self):
        resposta = self.client.post(self.url_lista, self.dados(dt_inicio_letivo='2026-08-01'), format='json')

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('dt_fim_letivo', resposta.data)

    def test_periodo_letivo_com_fim_antes_do_inicio_e_recusado(self):
        resposta = self.client.post(
            self.url_lista,
            self.dados(dt_inicio_letivo='2026-12-01', dt_fim_letivo='2026-08-01'),
            format='json',
        )
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_periodo_letivo_valido_e_gravado(self):
        resposta = self.client.post(
            self.url_lista,
            self.dados(dt_inicio_letivo='2026-08-01', dt_fim_letivo='2026-12-15'),
            format='json',
        )
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['turma']['dt_fim_letivo'], '2026-12-15')

    # FA3 ----------------------------------------------------------
    def test_inativa_turma_com_m04(self):
        turma = self.criar_turma()

        resposta = self.client.post(reverse('turma-inativar', kwargs={'pk': turma.pk}))

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.TURMA_M04)
        turma.refresh_from_db()
        self.assertFalse(turma.ind_ativo)

        # Some da listagem padrão de turmas ativas.
        lista = self.client.get(self.url_lista)
        self.assertEqual(lista.data['count'], 0)

    def test_inativacao_bloqueada_com_movimentacao_retorna_m07(self):
        turma = self.criar_turma()

        with mock.patch('turmas.views.turma_tem_movimentacao', return_value=True):
            resposta = self.client.post(reverse('turma-inativar', kwargs={'pk': turma.pk}))

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.TURMA_M07)
        turma.refresh_from_db()
        self.assertTrue(turma.ind_ativo)


class RemoverMatriculaTests(APITestCase):
    """UC_002: remoção de aluno da turma com justificativa (MSG03 / MSG06)."""

    JUSTIFICATIVA = 'Aluno trancou a disciplina neste semestre.'

    @classmethod
    def setUpTestData(cls):
        grupo_prof, _ = Group.objects.get_or_create(name='PROFESSOR_DISCIPLINA')
        grupo_aluno, _ = Group.objects.get_or_create(name='ALUNO')

        cls.curso = Curso.objects.create(sigla='ES', nome='Engenharia de Software')

        cls.professor = Usuario.objects.create_user(
            username='prof@uea.edu.br',
            email='prof@uea.edu.br',
            password='senha12345',
        )
        cls.professor.groups.add(grupo_prof)

        cls.outro_professor = Usuario.objects.create_user(
            username='outro@uea.edu.br',
            email='outro@uea.edu.br',
            password='senha12345',
        )
        cls.outro_professor.groups.add(grupo_prof)

        cls.aluno = Usuario.objects.create_user(
            username='aluno@uea.edu.br',
            email='aluno@uea.edu.br',
            password='senha12345',
            first_name='Ana',
            id_curso_origem=cls.curso,
        )
        cls.aluno.groups.add(grupo_aluno)

        cls.turma = Turma.objects.create(
            ano_letivo=2026,
            periodo_letivo=2,
            cod_turma='ES-TCC1',
            id_curso=cls.curso,
            id_docente_resp=cls.professor,
            ind_nivel_tcc='TCC1',
        )

    def setUp(self):
        self.matricula = Matricula.objects.create(
            id_turma=self.turma,
            id_aluno=self.aluno,
            id_curso_origem_aluno=self.curso,
            tp_ingresso='INCLUSAO_DIRETA',
        )
        self.url = reverse(
            'remover-matricula',
            kwargs={'pk': self.turma.pk, 'id_aluno': self.aluno.pk},
        )

    def test_remove_com_justificativa_valida(self):
        self.client.force_authenticate(self.professor)

        resposta = self.client.post(
            self.url,
            {'txt_justificativa_remocao': self.JUSTIFICATIVA},
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.MSG03)

        self.matricula.refresh_from_db()
        self.assertEqual(self.matricula.status_matricula, 'REMOVIDA')
        self.assertEqual(
            self.matricula.txt_justificativa_remocao, self.JUSTIFICATIVA
        )

        # O e-mail vai para a fila, nunca é enviado direto.
        email = FilaEmail.objects.get()
        self.assertEqual(email.destinatario, self.aluno.email)
        self.assertIn(self.JUSTIFICATIVA, email.corpo_html)

    def test_justificativa_curta_retorna_msg06(self):
        self.client.force_authenticate(self.professor)

        resposta = self.client.post(
            self.url,
            {'txt_justificativa_remocao': 'curta'},
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            resposta.data['txt_justificativa_remocao'][0], messages.MSG06
        )
        self.matricula.refresh_from_db()
        self.assertEqual(self.matricula.status_matricula, 'ATIVA')
        self.assertFalse(FilaEmail.objects.exists())

    def test_sem_justificativa_retorna_msg06(self):
        self.client.force_authenticate(self.professor)

        resposta = self.client.post(self.url, {}, format='json')

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            resposta.data['txt_justificativa_remocao'][0], messages.MSG06
        )

    def test_professor_nao_responsavel_recebe_403(self):
        self.client.force_authenticate(self.outro_professor)

        resposta = self.client.post(
            self.url,
            {'txt_justificativa_remocao': self.JUSTIFICATIVA},
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_403_FORBIDDEN)
        self.matricula.refresh_from_db()
        self.assertEqual(self.matricula.status_matricula, 'ATIVA')

    def test_aluno_nao_pode_remover(self):
        self.client.force_authenticate(self.aluno)

        resposta = self.client.post(
            self.url,
            {'txt_justificativa_remocao': self.JUSTIFICATIVA},
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_403_FORBIDDEN)

    def test_matricula_ja_removida_retorna_404(self):
        self.matricula.status_matricula = 'REMOVIDA'
        self.matricula.save()
        self.client.force_authenticate(self.professor)

        resposta = self.client.post(
            self.url,
            {'txt_justificativa_remocao': self.JUSTIFICATIVA},
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)
