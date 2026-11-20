from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from core.models import Curso, FilaEmail
from usuarios.models import Usuario

from . import messages
from .models import Matricula, Turma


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
