"""Cifragem simétrica de segredos guardados no banco (ex.: tokens do Google).

A chave vem da variável de ambiente TOKENS_FERNET_KEY (gere com
`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`).
Sem ela, deriva-se uma chave do SECRET_KEY (aceitável em desenvolvimento).
Trocar a chave invalida os tokens já gravados: os usuários reconectam.
"""

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


class SegredoIlegivel(Exception):
    """O valor não pôde ser decifrado (chave trocada ou dado corrompido)."""


def _fernet():
    chave = getattr(settings, 'TOKENS_FERNET_KEY', '')
    if not chave:
        digest = hashlib.sha256(f'sigot-tokens:{settings.SECRET_KEY}'.encode()).digest()
        chave = base64.urlsafe_b64encode(digest).decode()
    return Fernet(chave.encode() if isinstance(chave, str) else chave)


def cifrar(texto):
    if not texto:
        return ''
    return _fernet().encrypt(texto.encode()).decode()


def decifrar(cifrado):
    if not cifrado:
        return ''
    try:
        return _fernet().decrypt(cifrado.encode()).decode()
    except InvalidToken as erro:
        raise SegredoIlegivel('Token ilegível; reconecte a conta.') from erro
