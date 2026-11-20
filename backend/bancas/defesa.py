"""UC_009 - Avaliar Defesa e Emitir Documentação (regras de negócio)."""

from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import transaction
from django.db.models import Avg
from django.utils import timezone
from django.utils.html import escape
from rest_framework.exceptions import PermissionDenied

from avaliacao.services import media_final, nota_individual
from core.emails import enfileirar_email
from core.exceptions import ErroDeRegra
from tccs.models import TrabalhoTcc
from tccs.services import docente_apto, vincular
from turmas.models import Turma
from turmas.services import matricular

from . import documentos, messages
from .models import BancaDefesa, MembroBanca, NotaCriterioMembro, TransicaoTcc1Tcc2


NOTA_APROVACAO = Decimal('7.00')
STATUS_ABERTOS = ('AGENDADA', 'EM_ANDAMENTO')


def link_planilha(membro):
    return f'{settings.FRONTEND_URL.rstrip("/")}/planilha/{membro.token_acesso}'


# ---------------------------------------------------------------
# Planilha digital (P1-P4)
# ---------------------------------------------------------------

def membro_por_token(token):
    membro = (
        MembroBanca.objects
        .select_related(
            'id_banca__id_tcc__id_matricula__id_aluno',
            'id_banca__id_tcc__id_matricula__id_turma',
            'id_banca__id_tcc__id_matricula__id_curso_origem_aluno',
            'id_banca__id_instrumento_aval',
            'id_docente_interno',
            'id_avaliador_externo',
        )
        .filter(token_acesso=token)
        .first()
    )
    if membro is None or membro.id_banca.status_banca == 'CANCELADA':
        raise ErroDeRegra(messages.M_PLANILHA_INVALIDA, status_code=404)
    return membro


def criterios_da_banca(banca):
    return list(banca.id_instrumento_aval.criterios.all())


def _linhas_para_calculo(criterios, notas):
    return [
        {'vl_peso': c.vl_peso, 'vl_nota_max': c.vl_nota_max, 'vl_nota': notas[c.pk]}
        for c in criterios
    ]


def dados_planilha(membro):
    banca = membro.id_banca
    tcc = banca.id_tcc
    criterios = criterios_da_banca(banca)
    notas = {n.id_criterio_id: n.vl_nota_atribuida for n in membro.notas.all()}
    completa = all(c.pk in notas for c in criterios) and criterios

    return {
        'banca': {
            'id': banca.pk,
            'dt_defesa': banca.dt_defesa,
            'hr_inicio': banca.hr_inicio,
            'hr_fim': banca.hr_fim,
            'txt_local_link': banca.txt_local_link,
            'status_banca': banca.status_banca,
        },
        'trabalho': {
            'aluno': tcc.aluno.get_full_name() or tcc.aluno.email,
            'titulo': tcc.txt_titulo,
            'subtitulo': tcc.txt_subtitulo,
            'curso': tcc.id_matricula.id_curso_origem_aluno.nome,
            'nivel_tcc': tcc.turma.ind_nivel_tcc,
            'modalidade': tcc.get_tp_modalidade_display(),
        },
        'membro': {
            'id': membro.pk,
            'nome': membro.nome,
            'papel': membro.get_tp_papel_banca_display(),
            'ind_submetido': membro.ind_submetido,
            'dt_submissao': membro.dt_submissao,
            'txt_parecer_avaliador': membro.txt_parecer_avaliador,
            'vl_nota_individual': membro.vl_nota_individual,
        },
        'criterios': [
            {
                'id': c.pk,
                'nom_criterio': c.nom_criterio,
                'des_criterio': c.des_criterio,
                'vl_peso': c.vl_peso,
                'vl_nota_max': c.vl_nota_max,
                'vl_nota': notas.get(c.pk),
            }
            for c in criterios
        ],
        'nota_parcial': nota_individual(_linhas_para_calculo(criterios, notas)) if completa else None,
        'pode_editar': pode_editar(membro),
    }


def pode_editar(membro):
    banca = membro.id_banca
    return (
        not membro.ind_submetido
        and banca.status_banca in STATUS_ABERTOS
        and timezone.localdate() >= banca.dt_defesa
    )


def _validar_edicao(membro):
    banca = membro.id_banca
    if membro.ind_submetido:
        raise ErroDeRegra(messages.M_JA_SUBMETIDA, status_code=409)
    if banca.status_banca not in STATUS_ABERTOS:
        raise ErroDeRegra(messages.M_BANCA_ENCERRADA, status_code=409)
    if timezone.localdate() < banca.dt_defesa:
        raise ErroDeRegra(
            messages.M_ANTES_DA_DEFESA.format(DATA=banca.dt_defesa.strftime('%d/%m/%Y')),
            status_code=422,
        )


def _normalizar_notas(membro, notas_enviadas):
    """FE02: 0 <= nota <= nota máxima do critério (MSG04)."""
    criterios = {c.pk: c for c in criterios_da_banca(membro.id_banca)}
    resultado = {}
    for item in notas_enviadas or []:
        try:
            id_criterio = int(item.get('id_criterio'))
            valor = item.get('vl_nota')
        except (TypeError, ValueError, AttributeError):
            raise ErroDeRegra(messages.BANCA_AVAL_MSG04, status_code=422)

        criterio = criterios.get(id_criterio)
        if criterio is None:
            raise ErroDeRegra('Critério não pertence ao instrumento desta banca.', status_code=422)
        if valor in (None, ''):
            continue  # campo ainda vazio no rascunho
        try:
            nota = Decimal(str(valor).replace(',', '.')).quantize(Decimal('0.01'))
        except InvalidOperation:
            raise ErroDeRegra(messages.BANCA_AVAL_MSG04, status_code=422, campo=f'criterio_{id_criterio}')
        if nota < 0 or nota > criterio.vl_nota_max:
            raise ErroDeRegra(messages.BANCA_AVAL_MSG04, status_code=422, campo=f'criterio_{id_criterio}')
        resultado[id_criterio] = nota
    return resultado


def salvar_rascunho(membro, notas_enviadas, parecer=None):
    """P3: auto-save transacional das notas parciais."""
    _validar_edicao(membro)
    notas = _normalizar_notas(membro, notas_enviadas)

    with transaction.atomic():
        for id_criterio, nota in notas.items():
            NotaCriterioMembro.objects.update_or_create(
                id_membro_banca=membro, id_criterio_id=id_criterio,
                defaults={'vl_nota_atribuida': nota},
            )
        if parecer is not None:
            membro.txt_parecer_avaliador = str(parecer)[:1000]
            membro.save(update_fields=['txt_parecer_avaliador'])

        banca = membro.id_banca
        if banca.status_banca == 'AGENDADA':
            banca.status_banca = 'EM_ANDAMENTO'
            banca.save(update_fields=['status_banca', 'ts_modificacao'])

    membro.refresh_from_db()
    return membro


def submeter(membro, notas_enviadas, parecer=None):
    """P4: grava as notas finais e a nota individual ponderada (ind_submetido=1)."""
    salvar_rascunho(membro, notas_enviadas, parecer)

    criterios = criterios_da_banca(membro.id_banca)
    notas = {n.id_criterio_id: n.vl_nota_atribuida for n in membro.notas.all()}
    faltando = [c.nom_criterio for c in criterios if c.pk not in notas]
    if faltando:
        raise ErroDeRegra(
            messages.M_CRITERIOS_PENDENTES.format(CRITERIOS=', '.join(faltando)),
            status_code=422,
        )

    membro.vl_nota_individual = nota_individual(_linhas_para_calculo(criterios, notas))
    membro.ind_submetido = True
    membro.dt_submissao = timezone.now()
    membro.save(update_fields=['vl_nota_individual', 'ind_submetido', 'dt_submissao'])
    return membro


# ---------------------------------------------------------------
# Consolidação (P5-P8)
# ---------------------------------------------------------------

def exigir_presidente(usuario, banca):
    """Presidente = orientador da banca (membro com papel ORIENTADOR)."""
    if not banca.membros.filter(tp_papel_banca='ORIENTADOR', id_docente_interno=usuario).exists():
        raise PermissionDenied(messages.M_SOMENTE_PRESIDENTE)


def medias_por_criterio(banca):
    medias = dict(
        NotaCriterioMembro.objects
        .filter(id_membro_banca__id_banca=banca)
        .values('id_criterio')
        .annotate(media=Avg('vl_nota_atribuida'))
        .values_list('id_criterio', 'media')
    )
    return [
        {
            'nom_criterio': c.nom_criterio,
            'vl_peso': c.vl_peso,
            'vl_nota_max': c.vl_nota_max,
            'media': Decimal(medias[c.pk]).quantize(Decimal('0.01')) if c.pk in medias else None,
        }
        for c in criterios_da_banca(banca)
    ]


def resultado(media, ressalvas):
    if media < NOTA_APROVACAO:
        return 'REPROVADO'
    return 'APROVADO_COM_RESSALVAS' if ressalvas else 'APROVADO'


def consolidar(banca, ressalvas=''):
    if banca.status_banca == 'CONCLUIDA':
        raise ErroDeRegra(messages.M_JA_CONSOLIDADA, status_code=409)
    if banca.status_banca not in STATUS_ABERTOS:
        raise ErroDeRegra(messages.M_BANCA_ENCERRADA, status_code=409)

    membros = list(banca.membros.select_related('id_docente_interno__perfil_docente', 'id_avaliador_externo'))

    # FE01 / MSG03: identifica quem ainda não submeteu.
    pendentes = [m.nome for m in membros if not m.ind_submetido]
    if pendentes:
        raise ErroDeRegra(
            messages.BANCA_AVAL_MSG03.format(NOME_EXAMINADOR=', '.join(pendentes)),
            status_code=422,
        )

    ressalvas = (ressalvas or '').strip()[:1000]
    media = media_final([m.vl_nota_individual for m in membros])

    with transaction.atomic():
        banca.vl_media_final = media
        banca.ind_resultado = resultado(media, ressalvas)
        banca.txt_ressalvas = ressalvas
        banca.dt_consolidacao = timezone.now()
        banca.status_banca = 'CONCLUIDA'
        banca.save()

        ata, _ = documentos.emitir_ata(banca, medias_por_criterio(banca))
        banca.url_ata_pdf = ata.arquivo
        banca.save(update_fields=['url_ata_pdf'])

        _enviar_ata(banca, ata, membros)
        for membro in membros:  # RN02: declaração automática a todos
            declaracao, _ = documentos.emitir_declaracao(banca, membro)
            enfileirar_email(
                membro.email,
                'SIGOT: Declaração de Participação em Banca Examinadora',
                f'<p>Olá, {escape(membro.nome)}.</p>'
                f'<p>Segue em anexo a sua Declaração de Participação na banca de '
                f'"{escape(banca.id_tcc.txt_titulo)}" ({banca.dt_defesa:%d/%m/%Y}).</p>'
                f'<p>Código de verificação: <strong>{declaracao.cod_verificacao}</strong> — '
                f'<a href="{escape(documentos.url_verificacao(declaracao.cod_verificacao))}">verificar autenticidade</a>.</p>',
                anexo_arquivo=declaracao.arquivo,
                anexo_nome=f'declaracao_participacao_{declaracao.cod_verificacao}.pdf',
            )

    return banca, ata


def _enviar_ata(banca, ata, membros):
    """O aluno é o destinatário da Ata; a banca também recebe uma cópia."""
    destinatarios = {banca.id_tcc.aluno.email: banca.id_tcc.aluno.get_full_name() or banca.id_tcc.aluno.email}
    for m in membros:
        destinatarios.setdefault(m.email, m.nome)

    for email, nome in destinatarios.items():
        enfileirar_email(
            email,
            'SIGOT: Ata de Avaliação da defesa de TCC',
            f'<p>Olá, {escape(nome)}.</p>'
            f'<p>A banca de "{escape(banca.id_tcc.txt_titulo)}" foi consolidada. '
            f'Média final: <strong>{banca.vl_media_final:.2f}</strong> '
            f'({escape(banca.get_ind_resultado_display())}).</p>'
            f'<p>A Ata de Avaliação segue em anexo. Código de verificação: '
            f'<strong>{ata.cod_verificacao}</strong>.</p>',
            anexo_arquivo=ata.arquivo,
            anexo_nome=f'ata_avaliacao_{ata.cod_verificacao}.pdf',
        )


# ---------------------------------------------------------------
# FA01: avanço direto TCC1 -> TCC2 (RN03)
# ---------------------------------------------------------------

def motivo_inelegibilidade(banca):
    """None se elegível; senão o motivo (RN03)."""
    tcc = banca.id_tcc
    if banca.status_banca != 'CONCLUIDA':
        return 'A banca ainda não foi consolidada.'
    if tcc.turma.ind_nivel_tcc != 'TCC1':
        return 'O avanço direto vale apenas para trabalhos de TCC1.'
    if not (tcc.tp_modalidade == 'ARTIGO' and tcc.st_artigo == 'PUBLICADO' and tcc.cod_doi and tcc.url_link_artigo):
        return 'O trabalho precisa ser Artigo Publicado com DOI e link (UC_003).'
    if banca.ind_resultado != 'APROVADO':
        return 'O resultado da banca precisa ser APROVADO.'
    if TransicaoTcc1Tcc2.objects.filter(id_tcc_origem=tcc).exists():
        return 'Este trabalho já foi encaminhado para o TCC2.'
    return None


def periodo_seguinte(ano, periodo):
    return (ano, 2) if periodo == 1 else (ano + 1, 1)


def encaminhar_tcc2(banca):
    motivo = motivo_inelegibilidade(banca)
    if motivo:
        raise ErroDeRegra(motivo, status_code=422)

    tcc = banca.id_tcc
    origem = tcc.turma
    ano, periodo = periodo_seguinte(origem.ano_letivo, origem.periodo_letivo)
    aviso = ''

    turmas = Turma.objects.filter(
        ind_ativo=True, ind_nivel_tcc='TCC2', ano_letivo=ano, periodo_letivo=periodo,
        id_curso=origem.id_curso,
    )
    destino = turmas.filter(id_docente_resp=origem.id_docente_resp).first() or turmas.first()

    with transaction.atomic():
        transicao = TransicaoTcc1Tcc2.objects.create(
            id_tcc_origem=tcc,
            id_aluno=tcc.aluno,
            vl_nota_reproduzida=banca.vl_media_final,
            ano_periodo_destino=f'{ano}/{periodo}',
            status_transicao='PREALOCADO',
        )

        if destino is None:
            aviso = (
                f'Ainda não há turma de TCC2 de {origem.id_curso.sigla} em {ano}/{periodo}. '
                f'O aluno ficou pré-alocado; a matrícula será feita quando a turma existir.'
            )
        else:
            matricula = matricular(tcc.aluno, destino, 'INCLUSAO_DIRETA')
            novo = TrabalhoTcc.objects.create(
                id_matricula=matricula,
                **{campo: getattr(tcc, campo) for campo in (
                    'txt_titulo', 'txt_subtitulo', 'txt_area_interesse', 'tp_modalidade',
                    'st_artigo', 'txt_obs_artigo', 'url_link_artigo', 'cod_doi', 'txt_resumo',
                )},
            )
            vinculo = tcc.vinculo_ativo('ORIENTADOR')
            if vinculo and docente_apto(vinculo.id_docente):
                vincular(novo, vinculo.id_docente, 'ORIENTADOR')
            elif vinculo:
                aviso = 'O orientador não está apto (inativo ou sem Lattes); indique outro no TCC2.'

            transicao.id_tcc_destino = novo
            transicao.status_transicao = 'MATRICULADO'
            transicao.save(update_fields=['id_tcc_destino', 'status_transicao'])

    return transicao, aviso
