"""UC_008: rotas da integração com o Google Calendar (/api/v1/google/)."""

import urllib.parse

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpResponseRedirect
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import google_calendar as gc


Usuario = get_user_model()

M_NAO_CONFIGURADO = (
    'A integração com o Google Agenda não está configurada neste servidor. '
    'Use o arquivo .ics ou o link "Adicionar ao Google Agenda" dos e-mails.'
)


def _voltar_ao_frontend(**parametros):
    destino = f'{settings.FRONTEND_URL.rstrip("/")}/integracoes?{urllib.parse.urlencode(parametros)}'
    return HttpResponseRedirect(destino)


class GoogleStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        integracao = getattr(request.user, 'integracao_google', None)
        return Response({
            'configurado': gc.configurado(),
            'conectado': bool(integracao and integracao.ind_ativa),
            'dt_conexao': integracao.dt_conexao if integracao else None,
            'ultimo_erro': integracao.txt_ultimo_erro if integracao else '',
            'escopo': gc.ESCOPO,
        })


class GoogleConectarView(APIView):
    """Devolve a URL de consentimento; o frontend redireciona o navegador."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not gc.configurado():
            return Response({'detail': M_NAO_CONFIGURADO}, status=503)
        return Response({'url': gc.url_autorizacao(request.user)})


class GoogleCallbackView(APIView):
    """Retorno do Google (navegador, sem JWT): o usuário vem no state assinado."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        if not gc.configurado():
            return _voltar_ao_frontend(google='erro', motivo=M_NAO_CONFIGURADO)

        if request.query_params.get('error'):
            # Ex.: access_denied quando o usuário clica em "Cancelar".
            return _voltar_ao_frontend(google='erro', motivo='A autorização foi cancelada no Google.')

        try:
            id_usuario = gc.ler_state(request.query_params.get('state', ''))
            usuario = Usuario.objects.get(pk=id_usuario, is_active=True)
            tokens = gc.trocar_codigo(request.query_params.get('code', ''))
            gc.salvar_conexao(usuario, tokens)
        except Usuario.DoesNotExist:
            return _voltar_ao_frontend(google='erro', motivo='Usuário inválido.')
        except gc.ErroGoogle as erro:
            return _voltar_ao_frontend(google='erro', motivo=str(erro))

        resultado = gc.sincronizar_bancas_do_usuario(usuario)
        return _voltar_ao_frontend(google='conectado', eventos=resultado['sincronizados'])


class GoogleSincronizarView(APIView):
    """Reenvia as bancas agendadas do usuário (botão "Sincronizar agora")."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not gc.configurado():
            return Response({'detail': M_NAO_CONFIGURADO}, status=503)
        integracao = getattr(request.user, 'integracao_google', None)
        if not integracao or not integracao.ind_ativa:
            return Response({'detail': 'Conecte sua conta Google primeiro.'}, status=409)

        resultado = gc.sincronizar_bancas_do_usuario(request.user)
        return Response({
            'mensagem': f'{resultado["sincronizados"]} evento(s) sincronizado(s) com o Google Agenda.',
            **resultado,
        })


class GoogleDesconectarView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        gc.desconectar(request.user)
        return Response({'mensagem': 'Conta Google desconectada. Os convites .ics continuam sendo enviados por e-mail.'})
