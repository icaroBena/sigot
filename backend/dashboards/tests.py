from django.urls import reverse
from rest_framework import status

from core.models import ParametroSistema
from tccs.models import TrabalhoTcc, VinculoOrientacao
from tccs.tests import BaseTcc, criar_usuario
from turmas.models import Matricula


class AlertasSobrecargaTests(BaseTcc):
    """UC_004 A1.4: o alerta aparece para quem está em sobrecarga e some quando ela acaba."""

    def setUp(self):
        # Limite 2 para os cenários ficarem pequenos.
        ParametroSistema.objects.update_or_create(
            cod_parametro='LIMITE_IDEAL_ORIENTANDOS', defaults={'vlr_parametro': '2'},
        )
        self.url = reverse('dashboard-alertas-sobrecarga')

    def novo_tcc(self, n):
        aluno = criar_usuario(f'al{n}@uea.edu.br', 'ALUNO', id_curso_origem=self.curso)
        mat = Matricula.objects.create(
            id_turma=self.turma, id_aluno=aluno, id_curso_origem_aluno=self.curso, tp_ingresso='CODIGO_ACESSO',
        )
        return TrabalhoTcc.objects.create(
            id_matricula=mat, txt_titulo=f'T{n}', txt_area_interesse='X', tp_modalidade='MONOGRAFIA',
        )

    def vincular(self, tcc, docente, alerta):
        return VinculoOrientacao.objects.create(
            id_tcc=tcc, id_docente=docente, tp_vinculo='ORIENTADOR', ind_alerta_sobrecarga=alerta,
        )

    def sobrecarregar_orientador(self):
        """Ana chega a 2 orientandos (= limite); o 2º vínculo foi gravado com alerta."""
        self.vincular(self.novo_tcc(1), self.orientador, False)
        return self.vincular(self.novo_tcc(2), self.orientador, True)

    def test_docente_em_sobrecarga_ve_o_proprio_alerta(self):
        self.sobrecarregar_orientador()
        self.client.force_authenticate(self.orientador)

        resposta = self.client.get(self.url)

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data['meus_alertas']), 1)
        alerta = resposta.data['meus_alertas'][0]
        self.assertEqual(alerta['qtd_orientandos'], 2)
        self.assertEqual(alerta['limite'], 2)
        self.assertIn('você possui 2 orientandos', alerta['mensagem'])
        self.assertIsNone(resposta.data['docentes_em_sobrecarga'])

    def test_docente_sem_indicador_nao_ve_alerta(self):
        self.vincular(self.novo_tcc(1), self.outro_docente, False)
        self.client.force_authenticate(self.outro_docente)

        self.assertEqual(self.client.get(self.url).data['meus_alertas'], [])

    def test_alerta_some_quando_a_carga_cai(self):
        vinculo = self.sobrecarregar_orientador()
        self.client.force_authenticate(self.orientador)
        self.assertEqual(len(self.client.get(self.url).data['meus_alertas']), 1)

        # Um orientando sai (ex.: proposta cancelada): carga 1 < limite 2.
        primeiro = VinculoOrientacao.objects.exclude(pk=vinculo.pk).get(id_docente=self.orientador)
        primeiro.status_vinculo = 'ENCERRADO'
        primeiro.save()

        self.assertEqual(self.client.get(self.url).data['meus_alertas'], [])

    def test_alerta_some_quando_o_vinculo_marcado_e_substituido(self):
        vinculo = self.sobrecarregar_orientador()
        vinculo.status_vinculo = 'SUBSTITUIDO'
        vinculo.save()
        self.client.force_authenticate(self.orientador)

        self.assertEqual(self.client.get(self.url).data['meus_alertas'], [])

    def test_aumento_do_limite_remove_o_alerta(self):
        self.sobrecarregar_orientador()
        ParametroSistema.objects.filter(cod_parametro='LIMITE_IDEAL_ORIENTANDOS').update(vlr_parametro='10')
        self.client.force_authenticate(self.orientador)

        self.assertEqual(self.client.get(self.url).data['meus_alertas'], [])

    def test_professor_da_turma_ve_o_docente_em_sobrecarga(self):
        self.sobrecarregar_orientador()
        self.client.force_authenticate(self.professor)

        docentes = self.client.get(self.url).data['docentes_em_sobrecarga']

        self.assertEqual([d['nome_docente'] for d in docentes], ['Ana'])
        self.assertIn('Ana possui 2 orientandos', docentes[0]['mensagem'])

    def test_professor_de_outra_turma_nao_ve(self):
        self.sobrecarregar_orientador()
        self.client.force_authenticate(self.outro_professor)

        self.assertEqual(self.client.get(self.url).data['docentes_em_sobrecarga'], [])

    def test_coordenador_ve_todos(self):
        self.sobrecarregar_orientador()
        coordenador = criar_usuario('coord@uea.edu.br', 'COORDENADOR_CURSO')
        self.client.force_authenticate(coordenador)

        self.assertEqual(len(self.client.get(self.url).data['docentes_em_sobrecarga']), 1)

    def test_aluno_nao_acessa(self):
        self.client.force_authenticate(self.aluno)
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_403_FORBIDDEN)

    def test_cadastro_de_tcc_continua_funcionando_com_docente_em_sobrecarga(self):
        """O alerta é só visual: o cadastro (UC_003/UC_004) não é bloqueado."""
        self.sobrecarregar_orientador()
        self.client.force_authenticate(self.aluno)

        resposta = self.client.post(reverse('tcc-list-create'), {
            'txt_titulo': 'Novo', 'txt_area_interesse': 'ES', 'tp_modalidade': 'MONOGRAFIA',
            'id_orientador': self.orientador.pk,
        }, format='json')

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(resposta.data['alerta_sobrecarga'])
