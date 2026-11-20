
from rest_framework.exceptions import APIException


class ErroDeRegra(APIException):
    def __init__(self, mensagem, status_code=422):
        self.status_code = status_code
        super().__init__(detail={'detail': mensagem})
