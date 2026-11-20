from datetime import timedelta

from django.core import mail
from django.urls import reverse
from django.utils import timezone
from rest_framework import status

from avaliacao.models import CriterioRubrica, InstrumentoAvaliacao
from core.emails import enviar_pendentes
from core.models import FilaEmail
from tccs import messages as msg_tcc
from tccs.models import TrabalhoTcc, VinculoOrientacao
from tccs.tests import BaseTcc, criar_docente
from turmas.models import Turma

from . import messages, services
from .models import AvaliadorExterno, BancaDefesa, MembroBanca


def dia(delta):
    """Data relativa a hoje, no formato da API."""
    return (timezone.localdate() + timedelta(days=delta)).isoformat()


LIMITE = 40  # fechamento de notas daqui a 40 dias


class BaseBanca(BaseTcc):
    """Cenários do UC com datas relativas a hoje (limite de notas em hoje+40)."""

    def setUp(self):
        Turma.objects.filter(pk=self.turma.pk).update(dt_limite_notas=dia(LIMITE))

        self.tcc = TrabalhoTcc.objects.create(
            id_matricula=self.matricula, txt_titulo='SIGOT', txt_area_interesse='ES',
            tp_modalidade='MONOGRAFIA',
        )
        VinculoOrientacao.objects.create(id_tcc=self.tcc, id_docente=self.orientador, tp_vinculo='ORIENTADOR')

        self.instrumento = InstrumentoAvaliacao.objects.create(
            nom_instrumento='Rubrica', ind_nivel_tcc='AMBOS', tp_modalidade='AMBAS', ind_vigente=True,
        )
        CriterioRubrica.objects.create(
            id_instrumento=self.instrumento, nom_criterio='Geral', des_criterio='x',
            vl_peso=1, vl_nota_max=10,
        )

        self.client.force_authenticate(self.professor)

    def dados(self, **extra):
        base = {
            'id_tcc': self.tcc.pk,
            'dt_defesa': dia(10),
            'hr_inicio': '14:00',
            'hr_fim': '16:00',
            'txt_local_link': 'Auditório EST',
            'ids_docentes': [self.outro_docente.pk],
            'ids_externos': [],
        }
        base.update(extra)
        return base

    def agendar(self, **extra):
        return self.client.post(reverse('banca-list-create'), self.dados(**extra), format='json')


class AgendarBancaTests(BaseBanca):
    def test_agenda_banca_tcc1_com_orientador_e_examinador(self):
        resposta = self.agendar()

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['mensagem'], messages.BANCA_MSG01)

        banca = BancaDefesa.objects.get()
        self.assertEqual(banca.status_banca, 'AGENDADA')
        self.assertEqual(banca.id_instrumento_aval, self.instrumento)
        papeis = set(banca.membros.values_list('tp_papel_banca', flat=True))
        self.assertEqual(papeis, {'ORIENTADOR', 'EXAMINADOR_INTERNO'})
        self.assertEqual(len({m.token_acesso for m in banca.membros.all()}), 2)

        # Convites imediatos (aluno, orientador, examinador) com .ics + 3 lembretes agendados.
        convites = FilaEmail.objects.filter(dt_agendamento__isnull=True)
        self.assertEqual(convites.count(), 3)
        self.assertTrue(all('BEGIN:VCALENDAR' in e.anexo_ics for e in convites))
        self.assertIn('calendar.google.com', convites.first().corpo_html)

        lembretes = FilaEmail.objects.filter(chave_referencia=f'BANCA_LEMBRETE:{banca.pk}')
        self.assertEqual(lembretes.count(), 3)
        inicio, _ = services.inicio_e_fim(banca)
        self.assertEqual(lembretes.first().dt_agendamento, inicio - timedelta(hours=24))

    def test_tcc1_depois_do_limite_e_bloqueado(self):
        resposta = self.agendar(dt_defesa=dia(LIMITE + 1))

        self.assertEqual(resposta.status_code, 422)
        self.assertIn('Regra TCC1', resposta.data['detail'])

    def test_tcc2_dentro_dos_15_dias_retorna_msg03(self):
        """Cenário 2 do UC: defesa 8 dias antes do limite -> bloqueia."""
        Turma.objects.filter(pk=self.turma.pk).update(ind_nivel_tcc='TCC2')

        resposta = self.agendar(dt_defesa=dia(LIMITE - 8))

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.BANCA_MSG03)
        self.assertEqual(resposta.data['campo'], 'dt_defesa')

    def test_tcc2_com_20_dias_de_antecedencia_e_aceito(self):
        """Cenário 1 do UC: defesa 20 dias antes do limite -> aceita."""
        Turma.objects.filter(pk=self.turma.pk).update(ind_nivel_tcc='TCC2')

        self.assertEqual(self.agendar(dt_defesa=dia(LIMITE - 20)).status_code, status.HTTP_201_CREATED)

    def test_tcc2_exatamente_15_dias_antes_e_aceito(self):
        Turma.objects.filter(pk=self.turma.pk).update(ind_nivel_tcc='TCC2')

        self.assertEqual(self.agendar(dt_defesa=dia(LIMITE - 15)).status_code, status.HTTP_201_CREATED)

    def test_conflito_de_horario_retorna_msg04_com_nome(self):
        self.agendar()

        # Outro trabalho com o mesmo examinador em horário sobreposto.
        aluno2 = self.outro_aluno
        from turmas.models import Matricula
        mat2 = Matricula.objects.create(
            id_turma=self.turma, id_aluno=aluno2,
            id_curso_origem_aluno=self.curso, tp_ingresso='CODIGO_ACESSO',
        )
        tcc2 = TrabalhoTcc.objects.create(
            id_matricula=mat2, txt_titulo='Outro', txt_area_interesse='X', tp_modalidade='MONOGRAFIA',
        )
        terceiro = criar_docente('ori4@uea.edu.br', 'Diego')
        VinculoOrientacao.objects.create(id_tcc=tcc2, id_docente=terceiro, tp_vinculo='ORIENTADOR')

        resposta = self.agendar(id_tcc=tcc2.pk, hr_inicio='15:00', hr_fim='17:00')

        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(
            resposta.data['detail'],
            messages.BANCA_MSG04.format(NOME_DOCENTE='Bruno'),
        )

        # Horário encostado (16:00-18:00) não é conflito.
        self.assertEqual(
            self.agendar(id_tcc=tcc2.pk, hr_inicio='16:00', hr_fim='18:00').status_code,
            status.HTTP_201_CREATED,
        )

    def test_membro_sem_lattes_e_recusado(self):
        resposta = self.agendar(ids_docentes=[self.sem_lattes.pk])

        self.assertEqual(resposta.status_code, 422)
        self.assertIn('Carla', resposta.data['detail'])

    def test_sem_instrumento_vigente_e_recusado(self):
        self.instrumento.ind_vigente = False
        self.instrumento.save()

        resposta = self.agendar()
        self.assertEqual(resposta.status_code, 422)
        self.assertIn('instrumento de avaliação vigente', resposta.data['detail'])

    def test_sem_dt_limite_notas_e_recusado(self):
        Turma.objects.filter(pk=self.turma.pk).update(dt_limite_notas=None)

        resposta = self.agendar()
        self.assertEqual(resposta.data['detail'], messages.M_SEM_DT_LIMITE)

    def test_sem_examinador_e_recusado(self):
        resposta = self.agendar(ids_docentes=[], ids_externos=[])
        self.assertEqual(resposta.data['detail'], messages.M_SEM_EXAMINADOR)

    def test_professor_de_outra_turma_nao_agenda(self):
        self.client.force_authenticate(self.outro_professor)
        self.assertEqual(self.agendar().status_code, status.HTTP_403_FORBIDDEN)

    def test_aluno_nao_agenda(self):
        self.client.force_authenticate(self.aluno)
        self.assertEqual(self.agendar().status_code, status.HTTP_403_FORBIDDEN)

    def test_segunda_banca_para_o_mesmo_tcc_retorna_409(self):
        self.agendar()
        self.assertEqual(
            self.agendar(dt_defesa=dia(11)).status_code, status.HTTP_409_CONFLICT,
        )


class ExaminadorExternoTests(BaseBanca):
    def test_cadastra_externo_e_agenda_com_ele(self):
        resposta = self.client.post(reverse('banca-externos'), {
            'nom_completo': 'Maria Souza', 'email_externo': 'MARIA@ufam.edu.br',
            'titulacao': 'DOUTOR', 'instituicao_origem': 'UFAM',
        }, format='json')

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data['email_externo'], 'maria@ufam.edu.br')

        agendamento = self.agendar(ids_docentes=[], ids_externos=[resposta.data['id']])
        self.assertEqual(agendamento.status_code, status.HTTP_201_CREATED)
        self.assertTrue(MembroBanca.objects.filter(tp_papel_banca='EXAMINADOR_EXTERNO').exists())

    def test_externo_sem_titulacao_e_recusado_fe03(self):
        resposta = self.client.post(reverse('banca-externos'), {
            'nom_completo': 'Maria', 'email_externo': 'maria@ufam.edu.br',
            'titulacao': '', 'instituicao_origem': 'UFAM',
        }, format='json')

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('titulacao', resposta.data)

    def test_externo_com_email_invalido_e_recusado(self):
        resposta = self.client.post(reverse('banca-externos'), {
            'nom_completo': 'Maria', 'email_externo': 'nao-e-email',
            'titulacao': 'MESTRE', 'instituicao_origem': 'UFAM',
        }, format='json')
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)


class ReagendarBancaTests(BaseBanca):
    def test_reagenda_msg02_reenvia_ics_e_troca_lembrete(self):
        banca_id = self.agendar().data['banca']['id']
        FilaEmail.objects.filter(dt_agendamento__isnull=True).update(status_envio='ENVIADO')

        resposta = self.client.put(reverse('banca-detail', kwargs={'pk': banca_id}), {
            'dt_defesa': dia(13), 'hr_inicio': '09:00', 'hr_fim': '11:00',
            'txt_local_link': 'https://meet.google.com/abc',
        }, format='json')

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.BANCA_MSG02)

        banca = BancaDefesa.objects.get(pk=banca_id)
        self.assertEqual(banca.nr_sequencia_ics, 1)

        chave = f'BANCA_LEMBRETE:{banca_id}'
        self.assertEqual(FilaEmail.objects.filter(chave_referencia=chave, status_envio='CANCELADO').count(), 3)
        self.assertEqual(FilaEmail.objects.filter(chave_referencia=chave, status_envio='PENDENTE').count(), 3)

        novos_convites = FilaEmail.objects.filter(dt_agendamento__isnull=True, status_envio='PENDENTE')
        self.assertEqual(novos_convites.count(), 3)
        self.assertIn('SEQUENCE:1', novos_convites.first().anexo_ics)

    def test_reagendamento_revalida_regra_tcc2(self):
        Turma.objects.filter(pk=self.turma.pk).update(ind_nivel_tcc='TCC2')
        banca_id = self.agendar().data['banca']['id']

        resposta = self.client.put(reverse('banca-detail', kwargs={'pk': banca_id}), {
            'dt_defesa': dia(LIMITE - 5), 'hr_inicio': '09:00', 'hr_fim': '11:00',
            'txt_local_link': 'Sala 4',
        }, format='json')

        self.assertEqual(resposta.data['detail'], messages.BANCA_MSG03)


class FilaEmailComAnexoTests(BaseBanca):
    def test_envia_convite_com_ics_e_segura_lembrete(self):
        self.agendar()

        enviados = enviar_pendentes()

        self.assertEqual(enviados, 3)  # só os convites; lembretes aguardam
        self.assertEqual(len(mail.outbox), 3)
        anexo = mail.outbox[0].attachments[0]
        self.assertEqual(anexo[0] if isinstance(anexo, tuple) else anexo.filename, 'convite.ics')
        self.assertEqual(FilaEmail.objects.filter(status_envio='PENDENTE').count(), 3)


class MovimentacaoComBancaTests(BaseBanca):
    def test_tcc_com_banca_agendada_nao_cancela(self):
        self.agendar()
        self.client.force_authenticate(self.aluno)

        resposta = self.client.post(reverse('tcc-cancelar', kwargs={'pk': self.tcc.pk}))

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], msg_tcc.M_CANCELAMENTO_BLOQUEADO)
