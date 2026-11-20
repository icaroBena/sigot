"""UC_008: integração Google Calendar com a API SIMULADA.

Estes testes NÃO substituem o teste real: a especificação exige uma
autorização OAuth real e comunicação com a API (ver CLAUDE.md).
"""

from unittest import mock
from urllib.parse import parse_qs, urlparse

from django.test import override_settings
from django.urls import reverse
from rest_framework import status

from core.cripto import decifrar
from usuarios.models import IntegracaoGoogle

from . import google_calendar as gc
from .models import BancaDefesa, EventoGoogleBanca
from .tests import BaseBanca


class GoogleFalso:
    """Imita o endpoint de token e a Calendar API (eventos em memória)."""

    def __init__(self):
        self.eventos = {}
        self.chamadas = []
        self.refresh_valido = True
        self.escopo = gc.ESCOPO
        self.falhar_rede = False

    def __call__(self, metodo, url, dados=None, token=None, formulario=False):
        self.chamadas.append((metodo, url))
        if self.falhar_rede:
            raise gc.ErroGoogle('Falha de comunicação com o Google: timeout')

        if url == gc.URL_TOKEN:
            if dados['grant_type'] == 'authorization_code':
                if dados['code'] != 'codigo-bom':
                    return 400, {'error': 'invalid_grant'}
                return 200, {
                    'access_token': 'at-1', 'refresh_token': 'rt-1', 'expires_in': 3599, 'scope': self.escopo,
                }
            if not self.refresh_valido:
                return 400, {'error': 'invalid_grant'}
            return 200, {'access_token': 'at-2', 'expires_in': 3599}

        if url == gc.URL_REVOGAR:
            return 200, {}

        assert token, 'chamada à agenda sem token'
        eid = url.rsplit('/', 1)[-1]
        if metodo == 'POST':
            if dados['id'] in self.eventos:
                return 409, {'error': {'message': 'duplicate'}}
            self.eventos[dados['id']] = dict(dados)
            return 200, self.eventos[dados['id']]
        if metodo == 'PATCH':
            if eid not in self.eventos:
                return 404, {'error': {'message': 'Not Found'}}
            self.eventos[eid].update(dados)
            return 200, self.eventos[eid]
        if metodo == 'DELETE':
            if eid not in self.eventos:
                return 410, {}
            del self.eventos[eid]
            return 204, {}
        return 400, {}


@override_settings(GOOGLE_CLIENT_ID='cliente-teste', GOOGLE_CLIENT_SECRET='segredo-teste')
class GoogleCalendarTests(BaseBanca):
    def setUp(self):
        super().setUp()
        self.google = GoogleFalso()
        patcher = mock.patch('bancas.google_calendar._http', self.google)
        patcher.start()
        self.addCleanup(patcher.stop)

    def conectar(self, usuario):
        self.client.force_authenticate(usuario)
        url = self.client.post(reverse('google-conectar')).data['url']
        state = parse_qs(urlparse(url).query)['state'][0]
        self.client.force_authenticate(None)
        resposta = self.client.get(reverse('google-callback'), {'code': 'codigo-bom', 'state': state})
        return url, resposta

    def agendar_com_commit(self, **extra):
        self.client.force_authenticate(self.professor)
        with self.captureOnCommitCallbacks(execute=True):
            resposta = self.agendar(**extra)
        return resposta

    # OAuth -----------------------------------------------------------
    def test_url_de_autorizacao_pede_so_o_escopo_de_eventos(self):
        url, _ = self.conectar(self.orientador)
        consulta = parse_qs(urlparse(url).query)

        self.assertEqual(consulta['scope'], [gc.ESCOPO])
        self.assertEqual(consulta['access_type'], ['offline'])
        self.assertEqual(consulta['client_id'], ['cliente-teste'])

    def test_callback_salva_tokens_cifrados_e_volta_ao_frontend(self):
        _, resposta = self.conectar(self.orientador)

        self.assertEqual(resposta.status_code, 302)
        self.assertIn('/integracoes?google=conectado', resposta['Location'])
        integracao = IntegracaoGoogle.objects.get(id_usuario=self.orientador)
        self.assertNotIn('rt-1', integracao.refresh_token_cifrado)  # nunca em texto puro
        self.assertEqual(decifrar(integracao.refresh_token_cifrado), 'rt-1')

    def test_state_adulterado_e_recusado(self):
        resposta = self.client.get(reverse('google-callback'), {'code': 'codigo-bom', 'state': 'falso'})

        self.assertIn('google=erro', resposta['Location'])
        self.assertFalse(IntegracaoGoogle.objects.exists())

    def test_usuario_que_negou_permissao(self):
        resposta = self.client.get(reverse('google-callback'), {'error': 'access_denied', 'state': 'x'})
        self.assertIn('google=erro', resposta['Location'])

    def test_consentimento_sem_escopo_da_agenda_e_recusado(self):
        self.google.escopo = 'openid'
        _, resposta = self.conectar(self.orientador)

        self.assertIn('google=erro', resposta['Location'])
        self.assertFalse(IntegracaoGoogle.objects.exists())

    def test_status_e_desconectar(self):
        self.conectar(self.orientador)
        self.client.force_authenticate(self.orientador)

        self.assertTrue(self.client.get(reverse('google-status')).data['conectado'])
        self.client.post(reverse('google-desconectar'))

        self.assertFalse(IntegracaoGoogle.objects.exists())
        self.assertIn(('POST', gc.URL_REVOGAR), self.google.chamadas)

    # Eventos -----------------------------------------------------------
    def test_agendamento_cria_evento_so_para_quem_conectou(self):
        self.conectar(self.orientador)

        resposta = self.agendar_com_commit()

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        banca = BancaDefesa.objects.get()
        eid = gc.id_evento(banca, self.orientador)
        self.assertEqual(list(self.google.eventos), [eid])  # aluno e examinador não conectaram
        self.assertEqual(self.google.eventos[eid]['location'], 'Auditório EST')
        self.assertEqual(
            EventoGoogleBanca.objects.get(id_usuario=self.orientador).status_sync, 'SINCRONIZADO',
        )

    def test_reagendamento_atualiza_o_mesmo_evento_sem_duplicar(self):
        self.conectar(self.orientador)
        banca_id = self.agendar_com_commit().data['banca']['id']

        with self.captureOnCommitCallbacks(execute=True):
            self.client.put(reverse('banca-detail', kwargs={'pk': banca_id}), {
                'dt_defesa': self.dados()['dt_defesa'], 'hr_inicio': '09:00', 'hr_fim': '11:00',
                'txt_local_link': 'Sala 10',
            }, format='json')

        self.assertEqual(len(self.google.eventos), 1)
        evento = next(iter(self.google.eventos.values()))
        self.assertEqual(evento['location'], 'Sala 10')
        self.assertIn('T09:00:00', evento['start']['dateTime'])

    def test_sincronizar_duas_vezes_nao_duplica(self):
        self.conectar(self.orientador)
        self.agendar_com_commit()
        banca = BancaDefesa.objects.get()

        gc.sincronizar_banca(banca)
        gc.sincronizar_banca(banca)

        self.assertEqual(len(self.google.eventos), 1)

    def test_conectar_depois_envia_bancas_ja_agendadas(self):
        self.agendar_com_commit()
        self.assertEqual(self.google.eventos, {})

        _, resposta = self.conectar(self.orientador)

        self.assertIn('eventos=1', resposta['Location'])
        self.assertEqual(len(self.google.eventos), 1)

    def test_banca_cancelada_remove_evento(self):
        self.conectar(self.orientador)
        self.agendar_com_commit()
        banca = BancaDefesa.objects.get()

        with self.captureOnCommitCallbacks(execute=True):
            banca.status_banca = 'CANCELADA'
            banca.save()

        self.assertEqual(self.google.eventos, {})
        self.assertEqual(EventoGoogleBanca.objects.get().status_sync, 'CANCELADO')

    def test_token_expirado_e_renovado(self):
        self.conectar(self.orientador)
        IntegracaoGoogle.objects.filter(id_usuario=self.orientador).update(dt_expiracao_access=None)

        self.agendar_com_commit()

        self.assertEqual(len(self.google.eventos), 1)
        refresh = [c for c in self.google.chamadas if c == ('POST', gc.URL_TOKEN)]
        self.assertGreaterEqual(len(refresh), 2)  # troca do código + renovação

    def test_acesso_revogado_marca_integracao_e_nao_quebra_agendamento(self):
        self.conectar(self.orientador)
        IntegracaoGoogle.objects.filter(id_usuario=self.orientador).update(dt_expiracao_access=None)
        self.google.refresh_valido = False

        resposta = self.agendar_com_commit()

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        integracao = IntegracaoGoogle.objects.get(id_usuario=self.orientador)
        self.assertFalse(integracao.ind_ativa)
        self.assertIn('Conecte a conta novamente', integracao.txt_ultimo_erro)
        self.assertEqual(EventoGoogleBanca.objects.get().status_sync, 'ERRO')

    def test_falha_de_rede_nao_quebra_agendamento(self):
        self.conectar(self.orientador)
        self.google.falhar_rede = True

        resposta = self.agendar_com_commit()

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(EventoGoogleBanca.objects.get().status_sync, 'ERRO')

    def test_ics_continua_sendo_enviado_com_integracao(self):
        from core.models import FilaEmail

        self.conectar(self.orientador)
        self.agendar_com_commit()

        self.assertTrue(FilaEmail.objects.filter(anexo_ics__contains='BEGIN:VCALENDAR').exists())


class GoogleNaoConfiguradoTests(BaseBanca):
    @override_settings(GOOGLE_CLIENT_ID='', GOOGLE_CLIENT_SECRET='')
    def test_sem_credenciais_a_integracao_fica_desligada(self):
        self.client.force_authenticate(self.orientador)

        self.assertEqual(self.client.post(reverse('google-conectar')).status_code, 503)
        self.assertFalse(self.client.get(reverse('google-status')).data['configurado'])

        # O agendamento segue funcionando normalmente (só .ics).
        self.client.force_authenticate(self.professor)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.agendar().status_code, status.HTTP_201_CREATED)
