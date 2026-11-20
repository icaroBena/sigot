
from rest_framework.exceptions import APIException


class ErroDeRegra(APIException):
    def __init__(self, mensagem, status_code=422, campo=None):
        self.status_code = status_code
        detalhe = {'detail': mensagem}

        # Opcional: indica ao frontend qual campo destacar (ex.: FE01 do UC_001).
        if campo:
            detalhe['campo'] = campo

        super().__init__(detail=detalhe)
