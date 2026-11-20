
import re

from django.db import IntegrityError, transaction
from django.utils.html import escape

from core.emails import enfileirar_email
from core.exceptions import ErroDeRegra

from . import messages
from .models import Matricula


def normalizar_codigo(valor):
    limpo = re.sub(r'[^A-Za-z0-9]', '', valor or '').upper()

    if len(limpo) != 8:
        return None

    return f'{limpo[:4]}-{limpo[4:]}'


def ja_matriculado_no_periodo(aluno, turma):
    return Matricula.objects.filter(
        id_aluno=aluno,
        status_matricula='ATIVA',
        id_turma__ind_nivel_tcc=turma.ind_nivel_tcc,
        id_turma__ano_letivo=turma.ano_letivo,
        id_turma__periodo_letivo=turma.periodo_letivo,
    ).exists()


def matricular(aluno, turma, tipo_ingresso):
    if aluno.id_curso_origem_id is None:
        raise ErroDeRegra(messages.M_SEM_CURSO, status_code=422)

    if ja_matriculado_no_periodo(aluno, turma):
        raise ErroDeRegra(messages.MSG05, status_code=409)

    try:
        with transaction.atomic():
            return Matricula.objects.create(
                id_turma=turma,
                id_aluno=aluno,
                id_curso_origem_aluno=aluno.id_curso_origem,
                tp_ingresso=tipo_ingresso,
            )
    except IntegrityError:
        raise ErroDeRegra(messages.MSG05, status_code=409)


def turma_tem_movimentacao(turma):
    """UC_001, RN05: a turma tem atas homologadas ou bancas vinculadas?

    - Atas (UC_006): atas VALIDADAS dos trabalhos da turma.
    - Bancas (UC_008): bancas AGENDADAS, EM_ANDAMENTO ou CONCLUIDAS da turma.
    """
    # Import local: atas/bancas dependem de tccs, que depende de turmas.
    from atas.models import AtaReuniao
    from bancas.models import BancaDefesa

    tem_ata = AtaReuniao.objects.filter(
        id_tcc__id_matricula__id_turma=turma,
        status_ata='VALIDADA',
    ).exists()

    tem_banca = BancaDefesa.objects.filter(
        id_tcc__id_matricula__id_turma=turma,
        status_banca__in=['AGENDADA', 'EM_ANDAMENTO', 'CONCLUIDA'],
    ).exists()

    return tem_ata or tem_banca


def remover_matricula(turma, id_aluno, justificativa):
    try:
        matricula = Matricula.objects.select_related(
            'id_aluno'
        ).get(
            id_turma=turma,
            id_aluno_id=id_aluno,
            status_matricula='ATIVA',
        )
    except Matricula.DoesNotExist:
        raise ErroDeRegra(
            'Matrícula ativa não encontrada nesta turma.',
            status_code=404,
        )

    with transaction.atomic():
        matricula.status_matricula = 'REMOVIDA'
        matricula.txt_justificativa_remocao = justificativa
        matricula.save(
            update_fields=[
                'status_matricula',
                'txt_justificativa_remocao',
            ]
        )

        aluno = matricula.id_aluno

        corpo = (
            f'<p>Olá, {escape(aluno.first_name)}.</p>'
            f'<p>Você foi desvinculado da turma '
            f'{escape(str(turma))} ({escape(turma.ind_nivel_tcc)}).</p>'
            f'<p><strong>Motivo:</strong> '
            f'{escape(justificativa)}</p>'
        )

        enfileirar_email(
            aluno.email,
            'SIGOT: desvinculação da turma de TCC',
            corpo,
        )

    return matricula
