"""UC_008: integração com a Google Calendar API (OAuth 2.0, servidor web).

Fluxo:
1. /google/conectar/  -> URL de autorização do Google (state assinado).
2. Google redireciona para /google/callback/?code=...&state=...
3. O código é trocado por tokens (refresh token guardado CIFRADO).
4. Ao agendar/reagendar uma banca, o evento é criado/atualizado na agenda
   "primary" de cada participante conectado. Banca CANCELADA -> evento removido.

Sem bibliotecas extras: HTTP pela urllib (biblioteca padrão).
"""

import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.utils import timezone

from core.cripto import SegredoIlegivel, cifrar, decifrar


logger = logging.getLogger(__name__)

URL_AUTORIZACAO = 'https://accounts.google.com/o/oauth2/v2/auth'
URL_TOKEN = 'https://oauth2.googleapis.com/token'
URL_REVOGAR = 'https://oauth2.googleapis.com/revoke'
URL_EVENTOS = 'https://www.googleapis.com/calendar/v3/calendars/primary/events'

# Permissão mínima: criar/editar/excluir eventos (sem ler a agenda inteira).
ESCOPO = 'https://www.googleapis.com/auth/calendar.events'

SAL_STATE = 'sigot-google-oauth'
VALIDADE_STATE = 600  # segundos
TIMEOUT = 10


class ErroGoogle(Exception):
    """Falha de comunicação ou resposta inesperada da API."""


class ErroAutorizacaoGoogle(ErroGoogle):
    """Token revogado/expirado sem renovação: o usuário precisa reconectar."""


def configurado():
    return bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET)


# ---------------------------------------------------------------
# HTTP (isolado para os testes simularem a API)
# ---------------------------------------------------------------

def _http(metodo, url, dados=None, token=None, formulario=False):
    """Devolve (status, corpo_json). Não levanta exceção por status HTTP."""
    cabecalhos = {'Accept': 'application/json'}
    corpo = None
    if token:
        cabecalhos['Authorization'] = f'Bearer {token}'
    if dados is not None:
        if formulario:
            corpo = urllib.parse.urlencode(dados).encode()
            cabecalhos['Content-Type'] = 'application/x-www-form-urlencoded'
        else:
            corpo = json.dumps(dados).encode()
            cabecalhos['Content-Type'] = 'application/json'

    requisicao = urllib.request.Request(url, data=corpo, headers=cabecalhos, method=metodo)
    try:
        with urllib.request.urlopen(requisicao, timeout=TIMEOUT) as resposta:
            texto = resposta.read().decode() or '{}'
            return resposta.status, json.loads(texto)
    except urllib.error.HTTPError as erro:
        try:
            return erro.code, json.loads(erro.read().decode() or '{}')
        except ValueError:
            return erro.code, {}
    except (urllib.error.URLError, TimeoutError, ValueError) as erro:
        raise ErroGoogle(f'Falha de comunicação com o Google: {erro}') from erro


# ---------------------------------------------------------------
# OAuth 2.0
# ---------------------------------------------------------------

def url_autorizacao(usuario):
    state = signing.dumps({'u': usuario.pk}, salt=SAL_STATE)
    parametros = {
        'client_id': settings.GOOGLE_CLIENT_ID,
        'redirect_uri': settings.GOOGLE_REDIRECT_URI,
        'response_type': 'code',
        'scope': ESCOPO,
        'access_type': 'offline',        # para receber refresh token
        'prompt': 'select_account consent',             # garante refresh token ao reconectar
        'include_granted_scopes': 'true',
        'state': state,
    }
    return f'{URL_AUTORIZACAO}?{urllib.parse.urlencode(parametros)}'


def ler_state(state):
    """Valida a assinatura e a validade (10 min); devolve o id do usuário."""
    try:
        return signing.loads(state, salt=SAL_STATE, max_age=VALIDADE_STATE)['u']
    except (signing.BadSignature, KeyError, TypeError):
        raise ErroAutorizacaoGoogle('Pedido de conexão inválido ou expirado. Tente novamente.')


def trocar_codigo(codigo):
    status, corpo = _http('POST', URL_TOKEN, {
        'code': codigo,
        'client_id': settings.GOOGLE_CLIENT_ID,
        'client_secret': settings.GOOGLE_CLIENT_SECRET,
        'redirect_uri': settings.GOOGLE_REDIRECT_URI,
        'grant_type': 'authorization_code',
    }, formulario=True)

    if status != 200 or 'access_token' not in corpo:
        raise ErroAutorizacaoGoogle(f'O Google recusou a autorização ({corpo.get("error", status)}).')

    escopos = corpo.get('scope', '')
    if ESCOPO not in escopos.split():
        # Consentimento granular: o usuário pode ter desmarcado a agenda.
        raise ErroAutorizacaoGoogle('A permissão de eventos da agenda não foi concedida.')

    if not corpo.get('refresh_token'):
        raise ErroAutorizacaoGoogle('O Google não enviou o token de renovação. Tente conectar novamente.')

    return corpo


def salvar_conexao(usuario, tokens):
    from usuarios.models import IntegracaoGoogle

    integracao, _ = IntegracaoGoogle.objects.update_or_create(
        id_usuario=usuario,
        defaults={
            'refresh_token_cifrado': cifrar(tokens['refresh_token']),
            'access_token_cifrado': cifrar(tokens['access_token']),
            'dt_expiracao_access': timezone.now() + timedelta(seconds=int(tokens.get('expires_in', 3600))),
            'txt_escopos': tokens.get('scope', ESCOPO)[:500],
            'ind_ativa': True,
            'txt_ultimo_erro': '',
        },
    )
    return integracao


def desconectar(usuario):
    """Revoga no Google (melhor esforço) e apaga os tokens locais."""
    from usuarios.models import IntegracaoGoogle

    integracao = IntegracaoGoogle.objects.filter(id_usuario=usuario).first()
    if integracao is None:
        return
    try:
        token = decifrar(integracao.refresh_token_cifrado)
        _http('POST', URL_REVOGAR, {'token': token}, formulario=True)
    except (ErroGoogle, SegredoIlegivel):
        logger.warning('Não foi possível revogar o token Google do usuário %s.', usuario.pk)
    integracao.delete()


def _marcar_invalida(integracao, motivo):
    integracao.ind_ativa = False
    integracao.txt_ultimo_erro = motivo[:300]
    integracao.access_token_cifrado = ''
    integracao.save(update_fields=['ind_ativa', 'txt_ultimo_erro', 'access_token_cifrado'])


def access_token(integracao, forcar_renovacao=False):
    """Access token válido; renova pelo refresh token quando necessário."""
    expira = integracao.dt_expiracao_access
    if (
        not forcar_renovacao
        and integracao.access_token_cifrado
        and expira
        and expira - timedelta(seconds=60) > timezone.now()
    ):
        try:
            return decifrar(integracao.access_token_cifrado)
        except SegredoIlegivel:
            pass

    try:
        refresh = decifrar(integracao.refresh_token_cifrado)
    except SegredoIlegivel as erro:
        _marcar_invalida(integracao, str(erro))
        raise ErroAutorizacaoGoogle(str(erro))

    status, corpo = _http('POST', URL_TOKEN, {
        'client_id': settings.GOOGLE_CLIENT_ID,
        'client_secret': settings.GOOGLE_CLIENT_SECRET,
        'refresh_token': refresh,
        'grant_type': 'refresh_token',
    }, formulario=True)

    if status != 200 or 'access_token' not in corpo:
        motivo = 'Acesso ao Google revogado ou expirado. Conecte a conta novamente.'
        _marcar_invalida(integracao, motivo)
        raise ErroAutorizacaoGoogle(motivo)

    integracao.access_token_cifrado = cifrar(corpo['access_token'])
    integracao.dt_expiracao_access = timezone.now() + timedelta(seconds=int(corpo.get('expires_in', 3600)))
    integracao.save(update_fields=['access_token_cifrado', 'dt_expiracao_access'])
    return corpo['access_token']


def _api(integracao, metodo, url, dados=None):
    """Chamada autenticada; em 401 renova o token uma vez e repete."""
    status, corpo = _http(metodo, url, dados, token=access_token(integracao))
    if status == 401:
        status, corpo = _http(metodo, url, dados, token=access_token(integracao, forcar_renovacao=True))
    if status in (401, 403) and corpo.get('error', {}).get('status') in ('UNAUTHENTICATED', 'PERMISSION_DENIED'):
        motivo = 'O Google negou acesso à agenda. Conecte a conta novamente.'
        _marcar_invalida(integracao, motivo)
        raise ErroAutorizacaoGoogle(motivo)
    return status, corpo


# ---------------------------------------------------------------
# Eventos
# ---------------------------------------------------------------

def id_evento(banca, usuario):
    """ID determinístico (base32hex: a-v e 0-9) -> nunca duplica o evento."""
    return f'sigotbanca{banca.pk}u{usuario.pk}'


def corpo_evento(banca):
    from .services import descricao_evento, inicio_e_fim, titulo_evento

    inicio, fim = inicio_e_fim(banca)
    fuso = settings.TIME_ZONE
    return {
        'summary': titulo_evento(banca),
        'description': descricao_evento(banca),
        'location': banca.txt_local_link,
        'start': {'dateTime': inicio.isoformat(), 'timeZone': fuso},
        'end': {'dateTime': fim.isoformat(), 'timeZone': fuso},
        'reminders': {'useDefault': False, 'overrides': [{'method': 'popup', 'minutes': 24 * 60}]},
        'extendedProperties': {'private': {'sigot_banca': str(banca.pk)}},
    }


def gravar_evento(integracao, banca):
    """Cria ou atualiza o evento do participante (idempotente)."""
    eid = id_evento(banca, integracao.id_usuario)
    corpo = corpo_evento(banca)
    url_evento = f'{URL_EVENTOS}/{eid}'

    # 1) tenta atualizar (caso já exista)
    status, resposta = _api(integracao, 'PATCH', url_evento, {**corpo, 'status': 'confirmed'})
    if status == 200:
        return eid

    # 2) não existe -> cria com o ID determinístico
    if status in (404, 410):
        status, resposta = _api(integracao, 'POST', URL_EVENTOS, {**corpo, 'id': eid})
        if status in (200, 201):
            return eid
        if status == 409:  # criado em paralelo: atualiza
            status, resposta = _api(integracao, 'PATCH', url_evento, corpo)
            if status == 200:
                return eid

    raise ErroGoogle(f'Google Calendar respondeu {status}: {resposta.get("error", {}).get("message", "")}'[:300])


def remover_evento(integracao, banca):
    eid = id_evento(banca, integracao.id_usuario)
    status, resposta = _api(integracao, 'DELETE', f'{URL_EVENTOS}/{eid}')
    if status in (200, 204, 404, 410):
        return
    raise ErroGoogle(f'Google Calendar respondeu {status} ao remover o evento.')


def participantes_sigot(banca):
    """Usuários do SIGOT da banca: aluno + membros internos (orientador incluído)."""
    usuarios = {banca.id_tcc.aluno.pk: banca.id_tcc.aluno}
    for membro in banca.membros.select_related('id_docente_interno'):
        if membro.id_docente_interno_id:
            usuarios[membro.id_docente_interno_id] = membro.id_docente_interno
    return list(usuarios.values())


def sincronizar_banca(banca, cancelar=False):
    """Replica a banca nas agendas Google conectadas. Nunca levanta exceção."""
    from usuarios.models import IntegracaoGoogle

    from .models import EventoGoogleBanca

    if not configurado():
        return {'sincronizados': 0, 'erros': 0}

    usuarios = participantes_sigot(banca)
    integracoes = IntegracaoGoogle.objects.filter(
        id_usuario__in=usuarios, ind_ativa=True,
    ).select_related('id_usuario')

    contagem = {'sincronizados': 0, 'erros': 0}
    for integracao in integracoes:
        usuario = integracao.id_usuario
        try:
            if cancelar:
                remover_evento(integracao, banca)
                status_sync = 'CANCELADO'
            else:
                gravar_evento(integracao, banca)
                status_sync = 'SINCRONIZADO'
            erro = ''
            contagem['sincronizados'] += 1
        except ErroGoogle as falha:
            logger.warning('Google Calendar: banca %s, usuário %s: %s', banca.pk, usuario.pk, falha)
            status_sync, erro = 'ERRO', str(falha)[:300]
            contagem['erros'] += 1

        EventoGoogleBanca.objects.update_or_create(
            id_banca=banca,
            id_usuario=usuario,
            defaults={
                'id_evento_google': id_evento(banca, usuario),
                'status_sync': status_sync,
                'txt_ultimo_erro': erro,
            },
        )

    return contagem


def sincronizar_bancas_do_usuario(usuario):
    """Após conectar: envia as bancas AGENDADAS futuras do usuário."""
    from django.db.models import Q

    from .models import BancaDefesa

    bancas = BancaDefesa.objects.filter(
        Q(id_tcc__id_matricula__id_aluno=usuario) | Q(membros__id_docente_interno=usuario),
        status_banca='AGENDADA',
        dt_defesa__gte=timezone.localdate(),
    ).distinct()

    total = {'sincronizados': 0, 'erros': 0}
    for banca in bancas:
        parcial = sincronizar_banca(banca)
        total['sincronizados'] += parcial['sincronizados']
        total['erros'] += parcial['erros']
    return total
