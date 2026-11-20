"""Regras do UC_007 (instrumentos e critérios) usadas também pelo UC_009."""

from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Q

from .models import CriterioRubrica, InstrumentoAvaliacao


DEZ = Decimal('10.00')
CEM = Decimal('100.00')
DUAS_CASAS = Decimal('0.01')


# ---------------------------------------------------------------
# RN01: escala que fecha 10,00 pontos ou 100% dos pesos
# ---------------------------------------------------------------

def modo_da_escala(criterios):
    """Devolve 'PONTOS' (Σ nota máx = 10), 'PESOS' (Σ pesos = 100) ou None."""
    soma_notas = sum((Decimal(c['vl_nota_max']) for c in criterios), Decimal('0'))
    soma_pesos = sum((Decimal(c['vl_peso']) for c in criterios), Decimal('0'))

    if soma_notas == DEZ:
        return 'PONTOS'
    if soma_pesos == CEM:
        return 'PESOS'
    return None


def calcular_nota(criterios_com_nota):
    """Nota final de 0,00 a 10,00 com Decimal (RNF01; usada no UC_009).

    criterios_com_nota: lista de dicts com vl_peso, vl_nota_max e vl_nota.
    - PONTOS: nota = soma das notas dos critérios.
    - PESOS:  nota = Σ (nota / nota_máx × peso) / 10.
    """
    modo = modo_da_escala(criterios_com_nota)
    if modo == 'PONTOS':
        total = sum((Decimal(c['vl_nota']) for c in criterios_com_nota), Decimal('0'))
    elif modo == 'PESOS':
        total = sum(
            (
                Decimal(c['vl_nota']) / Decimal(c['vl_nota_max']) * Decimal(c['vl_peso'])
                for c in criterios_com_nota
            ),
            Decimal('0'),
        ) / DEZ
    else:
        raise ValueError('Instrumento com escala inválida (RN01).')

    return total.quantize(DUAS_CASAS, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------
# RN02 / RN03
# ---------------------------------------------------------------

def nota_individual(criterios_com_nota):
    """UC_009 RN01: N_i = Σ(nota_c × peso_c) / Σ peso_c, com Decimal.

    Cada nota é antes levada à escala 0-10 (nota / nota_máx × 10), para que
    critérios com notas máximas diferentes (modo PONTOS do UC_007) fiquem
    comparáveis. Com nota máxima 10 em todos, é exatamente a fórmula do UC.
    """
    soma_pesos = sum((Decimal(c['vl_peso']) for c in criterios_com_nota), Decimal('0'))
    if soma_pesos == 0:
        raise ValueError('Instrumento sem pesos (RN01).')

    soma = sum(
        (
            Decimal(c['vl_nota']) / Decimal(c['vl_nota_max']) * DEZ * Decimal(c['vl_peso'])
            for c in criterios_com_nota
        ),
        Decimal('0'),
    )
    return (soma / soma_pesos).quantize(DUAS_CASAS, rounding=ROUND_HALF_UP)


def media_final(notas_individuais):
    """UC_009 RN01: M_final = Σ N_i / k, arredondada na 2ª casa (half-up)."""
    notas = [Decimal(n) for n in notas_individuais]
    if not notas:
        raise ValueError('Nenhuma nota individual.')
    return (sum(notas, Decimal('0')) / len(notas)).quantize(DUAS_CASAS, rounding=ROUND_HALF_UP)


def instrumento_em_uso(instrumento):
    """RN02: o instrumento já foi usado em banca com notas lançadas?

    Usa só estruturas oficiais já existentes (UC_008, seção 8.1):
    - tb_banca_defesa.id_instrumento_aval  (banca que usa o instrumento)
    - tb_membro_banca.vl_nota_individual   (nota lançada pelo examinador)

    Bancas CANCELADAS não contam (não houve avaliação). Bancas REALIZADAS
    e AGENDADAS com alguma nota lançada contam.

    UC_009 (integrado): também conta qualquer nota por critério já lançada
    em tb_nota_criterio_membro (inclusive rascunho do auto-save), porque
    essas notas apontam para os critérios desta versão do instrumento.
    """
    # Import local: bancas depende de avaliacao (evita import circular).
    from bancas.models import MembroBanca, NotaCriterioMembro

    nota_individual = MembroBanca.objects.filter(
        id_banca__id_instrumento_aval=instrumento,
        vl_nota_individual__isnull=False,
    ).exclude(id_banca__status_banca='CANCELADA').exists()

    nota_por_criterio = NotaCriterioMembro.objects.filter(
        id_criterio__id_instrumento=instrumento,
    ).exclude(id_membro_banca__id_banca__status_banca='CANCELADA').exists()

    return nota_individual or nota_por_criterio


def _conflitantes(nivel, modalidade):
    """RN03: AMBOS/AMBAS se sobrepõem a qualquer nível/modalidade."""
    filtro_nivel = Q(ind_nivel_tcc=nivel) | Q(ind_nivel_tcc='AMBOS')
    if nivel == 'AMBOS':
        filtro_nivel = Q()

    filtro_modalidade = Q(tp_modalidade=modalidade) | Q(tp_modalidade='AMBAS')
    if modalidade == 'AMBAS':
        filtro_modalidade = Q()

    return InstrumentoAvaliacao.objects.filter(
        filtro_nivel, filtro_modalidade, ind_ativo=True, ind_vigente=True,
    )


def arquivar_conflitantes(instrumento):
    """Ao marcar como vigente, os demais do mesmo contexto viram Histórico."""
    if not instrumento.ind_vigente:
        return
    (
        _conflitantes(instrumento.ind_nivel_tcc, instrumento.tp_modalidade)
        .exclude(pk=instrumento.pk)
        .update(ind_vigente=False)
    )


def instrumento_vigente(nivel_tcc, modalidade):
    """Instrumento a usar numa banca (UC_008/UC_009): o mais específico primeiro."""
    candidatos = _conflitantes(nivel_tcc, modalidade)
    return (
        candidatos.filter(ind_nivel_tcc=nivel_tcc, tp_modalidade=modalidade).first()
        or candidatos.first()
    )


def _gravar_criterios(instrumento, criterios):
    CriterioRubrica.objects.bulk_create([
        CriterioRubrica(id_instrumento=instrumento, nr_ordem=ordem, **criterio)
        for ordem, criterio in enumerate(criterios, start=1)
    ])


def criar_instrumento(dados, criterios):
    with transaction.atomic():
        instrumento = InstrumentoAvaliacao.objects.create(**dados)
        _gravar_criterios(instrumento, criterios)
        arquivar_conflitantes(instrumento)
    return instrumento


def atualizar_instrumento(instrumento, dados, criterios):
    """FA2: UPDATE direto ou nova versão (RN02). Devolve o instrumento vigente."""
    with transaction.atomic():
        if instrumento_em_uso(instrumento):
            # Preserva a versão aplicada e grava os dados como nova versão.
            instrumento.ind_vigente = False
            instrumento.save(update_fields=['ind_vigente', 'ts_modificacao'])

            novo = InstrumentoAvaliacao.objects.create(
                **dados,
                nr_versao=instrumento.nr_versao + 1,
                id_instrumento_origem=instrumento,
            )
            _gravar_criterios(novo, criterios)
            arquivar_conflitantes(novo)
            return novo

        for campo, valor in dados.items():
            setattr(instrumento, campo, valor)
        instrumento.save()
        instrumento.criterios.all().delete()
        _gravar_criterios(instrumento, criterios)
        arquivar_conflitantes(instrumento)
        return instrumento


def inativar_instrumento(instrumento):
    instrumento.ind_ativo = False
    instrumento.ind_vigente = False
    instrumento.save(update_fields=['ind_ativo', 'ind_vigente', 'ts_modificacao'])
