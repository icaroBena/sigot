"""UC_010 - Dashboards por perfil e os 5 relatórios gerenciais."""

import shutil
import tempfile
from datetime import date, time
from decimal import Decimal

from django.test import override_settings
from django.urls import reverse
from rest_framework import status

from avaliacao.models import InstrumentoAvaliacao
from bancas.models import BancaDefesa, DocumentoEmitido, MembroBanca
from core.models import Curso
from tccs.models import TrabalhoTcc, VinculoOrientacao
from tccs.tests import BaseTcc, criar_usuario
from turmas.models import Matricula, Turma

from .views import MSG02

MEDIA_TESTE = tempfile.mkdtemp(prefix='sigot-rel-')


@override_settings(MEDIA_ROOT=MEDIA_TESTE)
class BaseDashboard(BaseTcc):
    """Turma SI-TCC1 2026/2 (BaseTcc) com:
    - Davi (SI): TCC monografia, orientadora Ana, banca CONCLUIDA aprovada 9,00;
    - Eva (curso EC, turma SI): TCC artigo publicado, orientadora Ana, sem banca.
    """

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TESTE, ignore_errors=True)

    def setUp(self):
        self.ec = Curso.objects.create(sigla='EC', nome='Engenharia de Computação')
        self.coordenador = criar_usuario('coord@uea.edu.br', 'COORDENADOR_CURSO', first_name='Cora')

        self.tcc = TrabalhoTcc.objects.create(
            id_matricula=self.matricula, txt_titulo='Monografia SIGOT', txt_area_interesse='ES', tp_modalidade='MONOGRAFIA',
        )
        VinculoOrientacao.objects.create(id_tcc=self.tcc, id_docente=self.orientador, tp_vinculo='ORIENTADOR')

        eva = criar_usuario('eva@uea.edu.br', 'ALUNO', first_name='Eva', id_curso_origem=self.ec)
        mat_eva = Matricula.objects.create(
            id_turma=self.turma, id_aluno=eva, id_curso_origem_aluno=self.ec, tp_ingresso='CODIGO_ACESSO',
        )
        tcc_eva = TrabalhoTcc.objects.create(
            id_matricula=mat_eva, txt_titulo='Artigo', txt_area_interesse='IA', tp_modalidade='ARTIGO', st_artigo='PUBLICADO',
        )
        VinculoOrientacao.objects.create(id_tcc=tcc_eva, id_docente=self.orientador, tp_vinculo='ORIENTADOR')

        instrumento = InstrumentoAvaliacao.objects.create(
            nom_instrumento='R', ind_nivel_tcc='AMBOS', tp_modalidade='AMBAS', ind_vigente=True,
        )
        self.banca = BancaDefesa.objects.create(
            id_tcc=self.tcc, id_instrumento_aval=instrumento, dt_defesa=date(2026, 11, 10),
            hr_inicio=time(14), hr_fim=time(16), txt_local_link='Sala 1',
            status_banca='CONCLUIDA', vl_media_final=Decimal('9.00'), ind_resultado='APROVADO',
        )
        MembroBanca.objects.create(id_banca=self.banca, id_docente_interno=self.orientador, tp_papel_banca='ORIENTADOR')
        MembroBanca.objects.create(id_banca=self.banca, id_docente_interno=self.outro_docente, tp_papel_banca='EXAMINADOR_INTERNO')

    def resumo(self, usuario, **params):
        self.client.force_authenticate(usuario)
        return self.client.get(reverse('dashboard-resumo'), {'ano': 2026, 'periodo': 2, **params})

    def relatorio(self, usuario, **params):
        self.client.force_authenticate(usuario)
        return self.client.get(reverse('relatorio-dados'), params)

    def exportar(self, usuario, **params):
        self.client.force_authenticate(usuario)
        return self.client.get(reverse('relatorio-exportar'), params)


def kpi(resposta, codigo):
    return next(k for k in resposta.data['kpis'] if k['codigo'] == codigo)


class DashboardTests(BaseDashboard):
    def test_orientador(self):
        r = self.resumo(self.orientador)

        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertEqual(r.data['visao'], 'ORIENTADOR')
        self.assertEqual(kpi(r, 'orientandos_ativos')['valor'], 2)
        self.assertEqual(kpi(r, 'orientacoes_concluidas')['valor'], 1)
        self.assertEqual(kpi(r, 'taxa_desistencia')['valor'], 0)

    def test_taxa_de_desistencia(self):
        TrabalhoTcc.objects.filter(txt_titulo='Artigo').update(ind_ativo=False)
        self.assertEqual(kpi(self.resumo(self.orientador), 'taxa_desistencia')['valor'], 50.0)

    def test_professor_da_disciplina_tem_as_duas_visoes(self):
        r = self.resumo(self.professor, visao='DISCIPLINA')

        self.assertEqual({v['codigo'] for v in r.data['visoes']}, {'ORIENTADOR', 'DISCIPLINA'})
        self.assertEqual(kpi(r, 'alunos')['valor'], 2)
        funil = {i['rotulo']: i['valor'] for i in r.data['graficos'][1]['itens']}
        self.assertEqual(funil['Concluídas'], 1)
        self.assertEqual(funil['Sem banca'], 1)
        # Sem atas: os 2 alunos estão em risco crítico (UC_006 RN03).
        self.assertEqual(kpi(r, 'risco')['valor'], 2)

    def test_coordenador(self):
        r = self.resumo(self.coordenador, visao='COORDENADOR')

        self.assertEqual(kpi(r, 'alunos')['valor'], 2)
        self.assertEqual(kpi(r, 'sem_orientador')['valor'], 0)
        # Docentes aptos: Ana e Bruno (Carla, sem Lattes, não conta) -> 2 × 10 = 20 vagas; 2 ocupadas.
        self.assertEqual(kpi(r, 'saldo_vagas')['valor'], 18)

    def test_visao_de_outro_perfil_e_negada(self):
        self.assertEqual(self.resumo(self.orientador, visao='COORDENADOR').status_code, status.HTTP_403_FORBIDDEN)

    def test_aluno_nao_acessa(self):
        self.assertEqual(self.resumo(self.aluno).status_code, status.HTTP_403_FORBIDDEN)


class RelatoriosTests(BaseDashboard):
    def test_r01_matriculados_x_defesas(self):
        r = self.relatorio(self.coordenador, tipo=1)
        self.assertEqual(r.data['linhas'], [['2026/2', 2, 1, '50,00']])

    def test_r02_agrupa_pelo_curso_de_origem_rn02(self):
        # A turma é de SI, mas a defesa é do Davi (origem SI). Eva (EC) não defendeu.
        r = self.relatorio(self.coordenador, tipo=2)
        self.assertEqual([l[0] for l in r.data['linhas']], ['SI'])

        BancaDefesa.objects.create(
            id_tcc=TrabalhoTcc.objects.get(txt_titulo='Artigo'), id_instrumento_aval=self.banca.id_instrumento_aval,
            dt_defesa=date(2026, 11, 11), hr_inicio=time(9), hr_fim=time(10), txt_local_link='S',
            status_banca='CONCLUIDA', ind_resultado='REPROVADO', vl_media_final=Decimal('5'),
        )
        linhas = {l[0]: l for l in self.relatorio(self.coordenador, tipo=2).data['linhas']}
        self.assertEqual(linhas['EC'][2:], [1, 0, 1])

    def test_r03_proporcao(self):
        r = self.relatorio(self.coordenador, tipo=3)
        self.assertEqual(sorted(r.data['linhas']), [['Artigo publicado', 1, '50,00'], ['Monografia', 1, '50,00']])

    def test_r04_orientandos_por_docente(self):
        r = self.relatorio(self.professor, tipo=4, ano=2026, periodo=2)
        self.assertEqual(r.data['linhas'][0][:4], ['Ana', 2, 0, 2])

    def test_r05_historico_proprio_e_permissao(self):
        r = self.relatorio(self.outro_docente, tipo=5)
        self.assertEqual(r.data['linhas'][0][-1], 'Examinador interno')

        # Orientador comum não emite histórico de outro docente.
        self.assertEqual(self.relatorio(self.outro_docente, tipo=5, id_docente=self.orientador.pk).status_code, 403)
        # Orientador comum não acessa os relatórios 1 a 4.
        self.assertEqual(self.relatorio(self.outro_docente, tipo=1).status_code, 403)

    def test_filtro_sem_registros_msg02(self):
        r = self.relatorio(self.coordenador, tipo=1, ano=2020, periodo=1)
        self.assertEqual(r.data['linhas'], [])
        self.assertEqual(r.data['mensagem'], MSG02)

        exportacao = self.exportar(self.coordenador, tipo=1, ano=2020, periodo=1, formato='csv')
        self.assertEqual(exportacao.status_code, 422)

    def test_exporta_csv_para_excel(self):
        resposta = self.exportar(self.coordenador, tipo=4, formato='csv')

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        conteudo = resposta.content.decode('utf-8')
        self.assertTrue(conteudo.startswith('﻿'))
        self.assertIn('Docente;TCC1;TCC2;Total', conteudo)

    def test_exporta_pdf_e_r05_tem_codigo_de_verificacao_rn03(self):
        resposta = self.exportar(self.outro_docente, tipo=5, formato='pdf')

        self.assertEqual(resposta['Content-Type'], 'application/pdf')
        self.assertTrue(resposta.content.startswith(b'%PDF'))
        doc = DocumentoEmitido.objects.get(tp_documento='HISTORICO_BANCAS')
        self.assertEqual(doc.id_docente, self.outro_docente)

        self.client.force_authenticate(None)
        verificacao = self.client.get(reverse('documento-verificar', kwargs={'codigo': doc.cod_verificacao}))
        self.assertEqual(verificacao.data['participante'], 'Bruno')

        # Os outros relatórios em PDF não geram código.
        self.exportar(self.coordenador, tipo=1, formato='pdf')
        self.assertEqual(DocumentoEmitido.objects.count(), 1)
