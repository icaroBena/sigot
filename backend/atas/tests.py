from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status

from core.models import FilaEmail
from tccs import messages as msg_tcc
from tccs.models import TrabalhoTcc, VinculoOrientacao
from tccs.tests import BaseTcc, criar_usuario
from turmas import messages as msg_turma
from turmas.models import Matricula, Turma

from . import messages
from .models import AtaReuniao


class BaseAtas(BaseTcc):
    def setUp(self):
        self.tcc = TrabalhoTcc.objects.create(
            id_matricula=self.matricula,
            txt_titulo='SIGOT', txt_area_interesse='ES', tp_modalidade='MONOGRAFIA',
        )
        VinculoOrientacao.objects.create(
            id_tcc=self.tcc, id_docente=self.orientador, tp_vinculo='ORIENTADOR',
        )

    def dados_ata(self, **extra):
        base = {
            'dt_reuniao': timezone.localdate().isoformat(),
            'txt_pauta_resumo': 'Discutimos o capítulo de fundamentação teórica.',
            'txt_proximos_passos': 'Revisar referências e escrever a metodologia.',
        }
        base.update(extra)
        return base

    def registrar(self, **extra):
        self.client.force_authenticate(self.aluno)
        return self.client.post(
            reverse('tcc-atas', kwargs={'pk': self.tcc.pk}), self.dados_ata(**extra), format='json',
        )

    def criar_ata(self, status_ata='PENDENTE_VALIDACAO', dias_atras=0):
        return AtaReuniao.objects.create(
            id_tcc=self.tcc,
            dt_reuniao=timezone.localdate() - timedelta(days=dias_atras),
            txt_pauta_resumo='x' * 30, txt_proximos_passos='y', status_ata=status_ata,
        )


class RegistrarAtaTests(BaseAtas):
    def test_registra_ata_pendente_e_envia_dois_emails(self):
        resposta = self.registrar()

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['mensagem'], messages.ATA_MSG01)
        self.assertEqual(resposta.data['ata']['status_ata'], 'PENDENTE_VALIDACAO')
        self.assertEqual(
            set(FilaEmail.objects.values_list('destinatario', flat=True)),
            {self.aluno.email, self.orientador.email},
        )

    def test_data_futura_retorna_422_msg04(self):
        amanha = (timezone.localdate() + timedelta(days=1)).isoformat()
        resposta = self.registrar(dt_reuniao=amanha)

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.ATA_MSG04)
        self.assertEqual(resposta.data['campo'], 'dt_reuniao')
        self.assertFalse(AtaReuniao.objects.exists())

    def test_pauta_curta_e_recusada(self):
        resposta = self.registrar(txt_pauta_resumo='curta')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(resposta.data['txt_pauta_resumo'][0], messages.M_PAUTA_CURTA)

    def test_sem_orientador_nao_registra(self):
        self.tcc.vinculos.update(status_vinculo='ENCERRADO')
        resposta = self.registrar()

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.M_SEM_ORIENTADOR)

    def test_orientador_nao_registra_ata(self):
        self.client.force_authenticate(self.orientador)
        resposta = self.client.post(
            reverse('tcc-atas', kwargs={'pk': self.tcc.pk}), self.dados_ata(), format='json',
        )
        self.assertEqual(resposta.status_code, status.HTTP_403_FORBIDDEN)

    def test_outro_aluno_nao_ve_as_atas(self):
        self.criar_ata()
        self.client.force_authenticate(self.outro_aluno)

        resposta = self.client.get(reverse('tcc-atas', kwargs={'pk': self.tcc.pk}))
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)


class PeriodoLetivoTests(BaseAtas):
    """RN01: a data da ata deve estar dentro do período letivo da turma."""

    def setUp(self):
        super().setUp()
        hoje = timezone.localdate()
        self.inicio = hoje - timedelta(days=30)
        self.fim = hoje + timedelta(days=60)  # fim no futuro: regra da data futura continua valendo
        Turma.objects.filter(pk=self.turma.pk).update(dt_inicio_letivo=self.inicio, dt_fim_letivo=self.fim)

    def test_dia_anterior_ao_inicio_bloqueia(self):
        resposta = self.registrar(dt_reuniao=(self.inicio - timedelta(days=1)).isoformat())

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['campo'], 'dt_reuniao')
        self.assertIn('período letivo', resposta.data['detail'])

    def test_primeiro_dia_do_periodo_e_permitido(self):
        resposta = self.registrar(dt_reuniao=self.inicio.isoformat())
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

    def test_data_intermediaria_e_permitida(self):
        resposta = self.registrar(dt_reuniao=(self.inicio + timedelta(days=10)).isoformat())
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)

    def test_hoje_dentro_do_periodo_e_permitido(self):
        self.assertEqual(self.registrar().status_code, status.HTTP_201_CREATED)

    def test_ultimo_dia_e_dia_seguinte_com_periodo_encerrado(self):
        # Período já encerrado: o último dia é aceito; o seguinte, não.
        fim = timezone.localdate() - timedelta(days=5)
        Turma.objects.filter(pk=self.turma.pk).update(dt_fim_letivo=fim)

        self.assertEqual(self.registrar(dt_reuniao=fim.isoformat()).status_code, status.HTTP_201_CREATED)

        resposta = self.registrar(dt_reuniao=(fim + timedelta(days=1)).isoformat())
        self.assertEqual(resposta.status_code, 422)
        self.assertIn('período letivo', resposta.data['detail'])

    def test_data_futura_dentro_do_periodo_continua_bloqueada_msg04(self):
        amanha = (timezone.localdate() + timedelta(days=1)).isoformat()
        resposta = self.registrar(dt_reuniao=amanha)
        self.assertEqual(resposta.data['detail'], messages.ATA_MSG04)

    def test_edicao_tambem_valida_o_periodo(self):
        ata = self.criar_ata(status_ata='DEVOLVIDA_AJUSTE')
        self.client.force_authenticate(self.aluno)

        resposta = self.client.put(
            reverse('ata-detail', kwargs={'pk': ata.pk}),
            self.dados_ata(dt_reuniao=(self.inicio - timedelta(days=1)).isoformat()),
            format='json',
        )
        self.assertEqual(resposta.status_code, 422)

    def test_turma_sem_periodo_so_aplica_regra_da_data_futura(self):
        Turma.objects.filter(pk=self.turma.pk).update(dt_inicio_letivo=None, dt_fim_letivo=None)
        antiga = (timezone.localdate() - timedelta(days=400)).isoformat()
        self.assertEqual(self.registrar(dt_reuniao=antiga).status_code, status.HTTP_201_CREATED)


class HomologarAtaTests(BaseAtas):
    def test_orientador_valida_ata_msg02(self):
        ata = self.criar_ata()
        self.client.force_authenticate(self.orientador)

        resposta = self.client.patch(reverse('ata-validar', kwargs={'pk': ata.pk}))

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.ATA_MSG02)
        ata.refresh_from_db()
        self.assertEqual(ata.status_ata, 'VALIDADA')
        self.assertIsNotNone(ata.dt_validacao_orientador)

    def test_coorientador_nao_valida(self):
        VinculoOrientacao.objects.create(
            id_tcc=self.tcc, id_docente=self.outro_docente, tp_vinculo='COORIENTADOR',
        )
        ata = self.criar_ata()
        self.client.force_authenticate(self.outro_docente)

        resposta = self.client.patch(reverse('ata-validar', kwargs={'pk': ata.pk}))
        self.assertEqual(resposta.status_code, status.HTTP_403_FORBIDDEN)

    def test_orientador_devolve_ata_msg03_e_notifica_aluno(self):
        ata = self.criar_ata()
        self.client.force_authenticate(self.orientador)

        resposta = self.client.patch(
            reverse('ata-devolver', kwargs={'pk': ata.pk}),
            {'txt_obs_devolucao': 'Detalhe melhor os próximos passos.'},
            format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.ATA_MSG03)
        ata.refresh_from_db()
        self.assertEqual(ata.status_ata, 'DEVOLVIDA_AJUSTE')
        self.assertEqual(FilaEmail.objects.get().destinatario, self.aluno.email)

    def test_devolucao_exige_observacao(self):
        ata = self.criar_ata()
        self.client.force_authenticate(self.orientador)

        resposta = self.client.patch(
            reverse('ata-devolver', kwargs={'pk': ata.pk}), {'txt_obs_devolucao': ''}, format='json',
        )
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_aluno_ajusta_ata_devolvida_e_volta_para_pendente(self):
        ata = self.criar_ata(status_ata='DEVOLVIDA_AJUSTE')
        self.client.force_authenticate(self.aluno)

        resposta = self.client.put(
            reverse('ata-detail', kwargs={'pk': ata.pk}), self.dados_ata(), format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        ata.refresh_from_db()
        self.assertEqual(ata.status_ata, 'PENDENTE_VALIDACAO')

    def test_ata_validada_e_imutavel_403_msg05(self):
        ata = self.criar_ata(status_ata='VALIDADA')
        self.client.force_authenticate(self.aluno)

        resposta = self.client.put(
            reverse('ata-detail', kwargs={'pk': ata.pk}), self.dados_ata(), format='json',
        )

        self.assertEqual(resposta.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(resposta.data['detail'], messages.ATA_MSG05)


class AssiduidadeTests(BaseAtas):
    def test_semaforo_da_turma(self):
        # Davi (self.aluno): última reunião há 20 dias -> ATENCAO
        self.criar_ata(status_ata='VALIDADA', dias_atras=20)
        self.criar_ata(dias_atras=40)

        # Aluno sem TCC/atas -> CRITICO
        sem_atas = criar_usuario('semata@uea.edu.br', 'ALUNO', first_name='Zeca', id_curso_origem=self.curso)
        Matricula.objects.create(
            id_turma=self.turma, id_aluno=sem_atas,
            id_curso_origem_aluno=self.curso, tp_ingresso='CODIGO_ACESSO',
        )

        self.client.force_authenticate(self.professor)
        resposta = self.client.get(reverse('turma-assiduidade', kwargs={'pk': self.turma.pk}))

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        linhas = {l['nome_aluno']: l for l in resposta.data['alunos']}

        davi = linhas['Davi']
        self.assertEqual(davi['total_atas'], 2)
        self.assertEqual(davi['atas_validadas'], 1)
        self.assertEqual(davi['dias_sem_reuniao'], 20)
        self.assertEqual(davi['faixa'], 'ATENCAO')

        self.assertEqual(linhas['Zeca']['faixa'], 'CRITICO')
        self.assertEqual(linhas['Zeca']['rotulo_faixa'], messages.FAIXA_CRITICO)

    def test_reuniao_recente_e_regular(self):
        self.criar_ata(dias_atras=3)
        self.client.force_authenticate(self.professor)

        resposta = self.client.get(reverse('turma-assiduidade', kwargs={'pk': self.turma.pk}))
        self.assertEqual(resposta.data['alunos'][0]['faixa'], 'REGULAR')

    def test_professor_de_outra_turma_nao_ve(self):
        self.client.force_authenticate(self.outro_professor)
        resposta = self.client.get(reverse('turma-assiduidade', kwargs={'pk': self.turma.pk}))
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)


class MovimentacaoBloqueiaTests(BaseAtas):
    """Integração: RN05 do UC_001 e FA3 do UC_003 com atas validadas."""

    def test_turma_com_ata_validada_nao_inativa_m07(self):
        self.criar_ata(status_ata='VALIDADA')
        self.client.force_authenticate(self.professor)

        resposta = self.client.post(reverse('turma-inativar', kwargs={'pk': self.turma.pk}))

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], msg_turma.TURMA_M07)

    def test_tcc_com_ata_validada_nao_cancela(self):
        self.criar_ata(status_ata='VALIDADA')
        self.client.force_authenticate(self.aluno)

        resposta = self.client.post(reverse('tcc-cancelar', kwargs={'pk': self.tcc.pk}))

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], msg_tcc.M_CANCELAMENTO_BLOQUEADO)

    def test_ata_apenas_pendente_nao_bloqueia_cancelamento(self):
        self.criar_ata()
        self.client.force_authenticate(self.aluno)

        resposta = self.client.post(reverse('tcc-cancelar', kwargs={'pk': self.tcc.pk}))
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
