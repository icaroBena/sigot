from decimal import Decimal
from unittest import mock

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from tccs.tests import criar_usuario

from . import messages, services
from .models import InstrumentoAvaliacao


def criterios_pontos():
    """Notas máximas somando 10,00 (modo PONTOS)."""
    return [
        {'nom_criterio': 'Apresentação Oral', 'des_criterio': 'Clareza', 'vl_peso': '1', 'vl_nota_max': '3.00'},
        {'nom_criterio': 'Domínio Técnico', 'des_criterio': 'Profundidade', 'vl_peso': '1', 'vl_nota_max': '4.00'},
        {'nom_criterio': 'Escrita', 'des_criterio': 'Qualidade do texto', 'vl_peso': '1', 'vl_nota_max': '3.00'},
    ]


class InstrumentosTests(APITestCase):
    def setUp(self):
        self.professor = criar_usuario('prof@uea.edu.br', 'PROFESSOR_DISCIPLINA')
        self.client.force_authenticate(self.professor)
        self.url = reverse('instrumento-list-create')

    def dados(self, **extra):
        base = {
            'nom_instrumento': 'Banca TCC1 - Monografia',
            'ind_nivel_tcc': 'TCC1',
            'tp_modalidade': 'MONOGRAFIA',
            'ind_vigente': True,
            'criterios': criterios_pontos(),
        }
        base.update(extra)
        return base

    def criar(self, **extra):
        return self.client.post(self.url, self.dados(**extra), format='json')

    # FA1 -----------------------------------------------------------
    def test_cadastra_instrumento_m01(self):
        resposta = self.criar()

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['mensagem'], messages.INST_M01)
        self.assertEqual(len(resposta.data['instrumento']['criterios']), 3)
        self.assertEqual(resposta.data['instrumento']['soma_notas'], '10.00')

    def test_pesos_somando_100_tambem_e_valido(self):
        criterios = [
            {'nom_criterio': 'A', 'des_criterio': 'a', 'vl_peso': '60', 'vl_nota_max': '10'},
            {'nom_criterio': 'B', 'des_criterio': 'b', 'vl_peso': '40', 'vl_nota_max': '10'},
        ]
        self.assertEqual(self.criar(criterios=criterios).status_code, status.HTTP_201_CREATED)

    def test_soma_invalida_retorna_m05(self):
        criterios = criterios_pontos()
        criterios[0]['vl_nota_max'] = '2.99'

        resposta = self.criar(criterios=criterios)

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.INST_M05)
        self.assertFalse(InstrumentoAvaliacao.objects.exists())

    def test_sem_criterios_retorna_m06(self):
        resposta = self.criar(criterios=[])

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.INST_M06)

    def test_novo_vigente_arquiva_o_anterior_rn03(self):
        primeiro = self.criar().data['instrumento']
        self.criar(nom_instrumento='Nova planilha')

        self.assertFalse(InstrumentoAvaliacao.objects.get(pk=primeiro['id']).ind_vigente)
        self.assertEqual(InstrumentoAvaliacao.objects.filter(ind_vigente=True).count(), 1)

    def test_vigencia_de_outro_contexto_nao_e_afetada(self):
        primeiro = self.criar().data['instrumento']
        self.criar(ind_nivel_tcc='TCC2')

        self.assertTrue(InstrumentoAvaliacao.objects.get(pk=primeiro['id']).ind_vigente)

    def test_ambos_arquiva_tcc1_e_tcc2(self):
        self.criar()
        self.criar(ind_nivel_tcc='TCC2')
        self.criar(ind_nivel_tcc='AMBOS', nom_instrumento='Geral')

        vigentes = InstrumentoAvaliacao.objects.filter(ind_vigente=True)
        self.assertEqual([i.nom_instrumento for i in vigentes], ['Geral'])

    def test_aluno_nao_mantem_instrumentos(self):
        aluno = criar_usuario('aluno@uea.edu.br', 'ALUNO')
        self.client.force_authenticate(aluno)

        self.assertEqual(self.criar().status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_403_FORBIDDEN)

    def test_orientador_consulta_mas_nao_cadastra(self):
        orientador = criar_usuario('ori@uea.edu.br', 'ORIENTADOR')
        self.client.force_authenticate(orientador)

        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_200_OK)
        self.assertEqual(self.criar().status_code, status.HTTP_403_FORBIDDEN)

    # FA2 -----------------------------------------------------------
    def test_atualiza_direto_m02(self):
        inst = self.criar().data['instrumento']
        criterios = criterios_pontos()
        criterios[0]['des_criterio'] = 'Nova descrição'

        resposta = self.client.put(
            reverse('instrumento-detail', kwargs={'pk': inst['id']}),
            self.dados(criterios=criterios, ts_modificacao=inst['ts_modificacao']),
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.INST_M02)
        self.assertFalse(resposta.data['nova_versao'])
        self.assertEqual(resposta.data['instrumento']['criterios'][0]['des_criterio'], 'Nova descrição')

    def test_instrumento_em_uso_gera_nova_versao_rn02(self):
        inst = self.criar().data['instrumento']

        with mock.patch('avaliacao.services.instrumento_em_uso', return_value=True):
            resposta = self.client.put(
                reverse('instrumento-detail', kwargs={'pk': inst['id']}),
                self.dados(ts_modificacao=inst['ts_modificacao']),
                format='json',
            )

        self.assertTrue(resposta.data['nova_versao'])
        self.assertEqual(resposta.data['instrumento']['nr_versao'], 2)
        antigo = InstrumentoAvaliacao.objects.get(pk=inst['id'])
        self.assertFalse(antigo.ind_vigente)
        self.assertEqual(antigo.criterios.count(), 3)  # preservado

    def test_timestamp_antigo_retorna_409_m07(self):
        inst = self.criar().data['instrumento']
        InstrumentoAvaliacao.objects.get(pk=inst['id']).save()

        resposta = self.client.put(
            reverse('instrumento-detail', kwargs={'pk': inst['id']}),
            self.dados(ts_modificacao=inst['ts_modificacao']),
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(resposta.data['detail'], messages.INST_M07)

    # FA3 -----------------------------------------------------------
    def test_inativa_instrumento_m04(self):
        inst = self.criar().data['instrumento']

        resposta = self.client.post(reverse('instrumento-inativar', kwargs={'pk': inst['id']}))

        self.assertEqual(resposta.data['mensagem'], messages.INST_M04)
        obj = InstrumentoAvaliacao.objects.get(pk=inst['id'])
        self.assertFalse(obj.ind_ativo)
        self.assertFalse(obj.ind_vigente)
        self.assertEqual(self.client.get(self.url).data, [])


class InstrumentoEmUsoTests(APITestCase):
    """RN02: instrumento_em_uso() consulta as notas lançadas nas bancas."""

    def setUp(self):
        from datetime import date, time

        from bancas.models import BancaDefesa, MembroBanca
        from tccs.models import TrabalhoTcc, VinculoOrientacao
        from tccs.tests import criar_docente
        from turmas.models import Matricula, Turma
        from core.models import Curso

        self.MembroBanca = MembroBanca
        self.BancaDefesa = BancaDefesa

        curso = Curso.objects.create(sigla='EC', nome='EC')
        prof = criar_usuario('p@uea.edu.br', 'PROFESSOR_DISCIPLINA')
        self.docente = criar_docente('d@uea.edu.br', 'Doc')
        self.docente2 = criar_docente('d2@uea.edu.br', 'Doc2')
        aluno = criar_usuario('a@uea.edu.br', 'ALUNO', id_curso_origem=curso)
        turma = Turma.objects.create(
            ano_letivo=2026, periodo_letivo=2, cod_turma='T1', id_curso=curso,
            id_docente_resp=prof, ind_nivel_tcc='TCC1',
        )
        mat = Matricula.objects.create(
            id_turma=turma, id_aluno=aluno, id_curso_origem_aluno=curso, tp_ingresso='CODIGO_ACESSO',
        )
        tcc = TrabalhoTcc.objects.create(
            id_matricula=mat, txt_titulo='T', txt_area_interesse='X', tp_modalidade='MONOGRAFIA',
        )
        VinculoOrientacao.objects.create(id_tcc=tcc, id_docente=self.docente, tp_vinculo='ORIENTADOR')

        self.instrumento = InstrumentoAvaliacao.objects.create(
            nom_instrumento='R', ind_nivel_tcc='AMBOS', tp_modalidade='AMBAS', ind_vigente=True,
        )
        self.banca = BancaDefesa.objects.create(
            id_tcc=tcc, id_instrumento_aval=self.instrumento, dt_defesa=date(2026, 11, 30),
            hr_inicio=time(14), hr_fim=time(16), txt_local_link='Sala 1',
        )
        self.m1 = MembroBanca.objects.create(
            id_banca=self.banca, id_docente_interno=self.docente, tp_papel_banca='ORIENTADOR',
        )
        self.m2 = MembroBanca.objects.create(
            id_banca=self.banca, id_docente_interno=self.docente2, tp_papel_banca='EXAMINADOR_INTERNO',
        )

    def test_sem_notas_retorna_false(self):
        self.assertFalse(services.instrumento_em_uso(self.instrumento))

    def test_com_uma_nota_retorna_true(self):
        self.m1.vl_nota_individual = Decimal('8.50')
        self.m1.save()
        self.assertTrue(services.instrumento_em_uso(self.instrumento))

    def test_com_varias_notas_retorna_true(self):
        self.MembroBanca.objects.filter(id_banca=self.banca).update(vl_nota_individual=Decimal('7.00'))
        self.assertTrue(services.instrumento_em_uso(self.instrumento))

    def test_banca_cancelada_nao_conta(self):
        self.m1.vl_nota_individual = Decimal('8.50')
        self.m1.save()
        self.BancaDefesa.objects.filter(pk=self.banca.pk).update(status_banca='CANCELADA')
        self.assertFalse(services.instrumento_em_uso(self.instrumento))

    def test_outro_instrumento_nao_e_afetado(self):
        self.m1.vl_nota_individual = Decimal('8.50')
        self.m1.save()
        outro = InstrumentoAvaliacao.objects.create(
            nom_instrumento='Outro', ind_nivel_tcc='TCC2', tp_modalidade='ARTIGO',
        )
        self.assertFalse(services.instrumento_em_uso(outro))

    def test_edicao_de_instrumento_com_nota_gera_nova_versao_de_verdade(self):
        """Integração real com o versionamento (sem mock)."""
        self.m1.vl_nota_individual = Decimal('8.50')
        self.m1.save()

        novo = services.atualizar_instrumento(
            self.instrumento,
            {'nom_instrumento': 'R v2', 'ind_nivel_tcc': 'AMBOS', 'tp_modalidade': 'AMBAS', 'ind_vigente': True},
            [{'nom_criterio': 'Geral', 'des_criterio': 'x', 'vl_peso': Decimal('1'), 'vl_nota_max': Decimal('10')}],
        )

        self.assertNotEqual(novo.pk, self.instrumento.pk)
        self.assertEqual(novo.nr_versao, 2)
        self.instrumento.refresh_from_db()
        self.assertFalse(self.instrumento.ind_vigente)
        # A banca continua apontando para a versão que ela usou.
        self.banca.refresh_from_db()
        self.assertEqual(self.banca.id_instrumento_aval_id, self.instrumento.pk)


class CalculoNotaTests(APITestCase):
    """RNF01: média com Decimal e duas casas (base do UC_009)."""

    def test_modo_pontos_soma_as_notas(self):
        criterios = [
            {'vl_peso': '1', 'vl_nota_max': '3', 'vl_nota': '2.5'},
            {'vl_peso': '1', 'vl_nota_max': '7', 'vl_nota': '6.25'},
        ]
        self.assertEqual(services.calcular_nota(criterios), Decimal('8.75'))

    def test_modo_pesos_media_ponderada(self):
        criterios = [
            {'vl_peso': '60', 'vl_nota_max': '10', 'vl_nota': '8'},
            {'vl_peso': '40', 'vl_nota_max': '10', 'vl_nota': '7'},
        ]
        self.assertEqual(services.calcular_nota(criterios), Decimal('7.60'))

    def test_arredondamento_meio_para_cima(self):
        criterios = [
            {'vl_peso': '33.33', 'vl_nota_max': '10', 'vl_nota': '10'},
            {'vl_peso': '33.33', 'vl_nota_max': '10', 'vl_nota': '5'},
            {'vl_peso': '33.34', 'vl_nota_max': '10', 'vl_nota': '0'},
        ]
        self.assertEqual(services.calcular_nota(criterios), Decimal('5.00'))
