"""UC_005 FA01 - Painel "Match Aluno-Orientador" (somente recomendação).

Nunca vincula ninguém: o vínculo continua sendo feito pelo UC_004 (o aluno
escolhe o orientador no cadastro do TCC; a troca é do Professor da Disciplina).

Pontuação de compatibilidade (0 a 100), comparando a área/tema do aluno com:
- tags de área do docente (tb_docente_area_interesse) ........ peso maior
- linhas de pesquisa do docente (perfil) ...................... peso médio
- palavras-chave do Lattes importado (perfil.dados_lattes) ..... peso menor
Ordenação (decisão de escopo 3): maior compatibilidade e, no empate,
menor carga de orientandos; docentes no limite ideal não são excluídos
(UC_004 RN01), só sinalizados.
"""

import re

from django.contrib.auth import get_user_model
from django.db.models import Count

from core.permissions import PERFIS_DOCENTES
from turmas.models import Matricula

from .models import VinculoOrientacao
from .services import limite_orientandos, normalizar_termo, vinculos_orientador_ativos


Usuario = get_user_model()

PONTOS_TAG_EXATA = 40
PONTOS_TAG_PARCIAL = 25
PONTOS_PALAVRA_LINHA = 6
PONTOS_PALAVRA_CHAVE = 5
TETO_LINHAS = 24
TETO_PALAVRAS_CHAVE = 15

STOPWORDS = {
    'para', 'como', 'entre', 'sobre', 'pela', 'pelo', 'pelas', 'pelos', 'com',
    'sem', 'das', 'dos', 'nas', 'nos', 'uma', 'uns', 'umas', 'de', 'da', 'do',
    'em', 'e', 'a', 'o', 'and', 'the', 'of', 'for', 'sistema', 'sistemas',
    'estudo', 'aplicacao', 'aplicacoes', 'uso', 'analise',
}


def termos_da_area(texto):
    """'IA; Redes de Computadores' -> {'ia', 'redes de computadores'}."""
    return {t.strip() for t in re.split(r'[,;/|\n]', normalizar_termo(texto)) if t.strip()}


def palavras(texto):
    return {
        p for p in re.findall(r'[a-z0-9]+', normalizar_termo(texto))
        if len(p) >= 4 and p not in STOPWORDS
    }


def pontuar(area_aluno, tags, linhas_pesquisa, palavras_chave):
    """Devolve (pontuação 0-100, termos que explicam a afinidade)."""
    area = normalizar_termo(area_aluno)
    if not area:
        return 0, []

    termos = termos_da_area(area_aluno)
    palavras_aluno = palavras(area_aluno)
    pontos = 0
    explicacao = []

    for tag in tags:
        tag_n = normalizar_termo(tag)
        if not tag_n:
            continue
        if tag_n in termos:
            pontos += PONTOS_TAG_EXATA
            explicacao.append(tag)
        elif tag_n in area or any(t in tag_n for t in termos if len(t) >= 4):
            pontos += PONTOS_TAG_PARCIAL
            explicacao.append(tag)

    comuns_linhas = palavras_aluno & palavras(linhas_pesquisa)
    pontos += min(len(comuns_linhas) * PONTOS_PALAVRA_LINHA, TETO_LINHAS)
    explicacao += sorted(comuns_linhas)

    chaves = {normalizar_termo(p) for p in palavras_chave}
    comuns_chave = {c for c in chaves if c in termos or c in area or palavras(c) & palavras_aluno}
    pontos += min(len(comuns_chave) * PONTOS_PALAVRA_CHAVE, TETO_PALAVRAS_CHAVE)
    explicacao += sorted(comuns_chave)

    # Remove repetidos mantendo a ordem.
    vistos, termos_finais = set(), []
    for t in explicacao:
        if t.lower() not in vistos:
            vistos.add(t.lower())
            termos_finais.append(t)

    return min(pontos, 100), termos_finais


def faixa(pontuacao):
    if pontuacao >= 60:
        return 'ALTA'
    if pontuacao >= 25:
        return 'MEDIA'
    if pontuacao > 0:
        return 'BAIXA'
    return 'NENHUMA'


def docentes_aptos():
    """Mesma regra do seletor do UC_004: ativo, perfil docente e com Lattes."""
    return (
        Usuario.objects
        .filter(is_active=True, groups__name__in=PERFIS_DOCENTES, perfil_docente__isnull=False)
        .exclude(perfil_docente__url_lattes='')
        .select_related('perfil_docente')
        .prefetch_related('areas_interesse')
        .distinct()
    )


def ranquear(area_aluno, ano=None, periodo=None, docentes=None):
    limite = limite_orientandos()
    cargas = dict(
        vinculos_orientador_ativos(ano, periodo)
        .values('id_docente')
        .annotate(total=Count('id'))
        .values_list('id_docente', 'total')
    )

    resultado = []
    for docente in (docentes if docentes is not None else docentes_aptos()):
        perfil = docente.perfil_docente
        tags = [a.nom_area_tag for a in docente.areas_interesse.all()]
        chaves = (perfil.dados_lattes or {}).get('palavras_chave', [])
        pontuacao, termos = pontuar(area_aluno, tags, perfil.txt_linhas_pesquisa, chaves)
        carga = cargas.get(docente.pk, 0)

        resultado.append({
            'id': docente.pk,
            'nome': docente.get_full_name() or docente.email,
            'email': docente.email,
            'titulacao': perfil.titulacao,
            'url_lattes': perfil.url_lattes,
            'areas': tags,
            'linhas_pesquisa': perfil.txt_linhas_pesquisa,
            'qtd_orientandos': carga,
            'limite': limite,
            'acima_limite': carga >= limite,
            'pontuacao': pontuacao,
            'compatibilidade': faixa(pontuacao),
            'termos_em_comum': termos,
            'lattes_importado': bool(perfil.dt_importacao_lattes),
        })

    resultado.sort(key=lambda d: (-d['pontuacao'], d['qtd_orientandos'], d['nome'].lower()))
    return resultado


def alunos_sem_orientador(usuario, perfis):
    """UC_005 RN02 (query 8.2): matrícula ATIVA em turma ativa sem orientador ATIVO."""
    com_orientador = VinculoOrientacao.objects.filter(
        tp_vinculo='ORIENTADOR',
        status_vinculo='ATIVO',
        id_tcc__ind_ativo=True,
    ).values('id_tcc__id_matricula')

    matriculas = (
        Matricula.objects
        .filter(status_matricula='ATIVA', id_turma__ind_ativo=True)
        .exclude(pk__in=com_orientador)
        .select_related('id_aluno', 'id_turma', 'id_curso_origem_aluno')
        .prefetch_related('trabalhos')
        .order_by('id_aluno__first_name')
    )

    # Professor da Disciplina vê as próprias turmas; coordenador e orientadores, todas.
    if 'PROFESSOR_DISCIPLINA' in perfis and 'COORDENADOR_CURSO' not in perfis and 'ORIENTADOR' not in perfis:
        matriculas = matriculas.filter(id_turma__id_docente_resp=usuario)

    docentes = list(docentes_aptos())
    linhas = []
    for m in matriculas:
        tcc = next((t for t in m.trabalhos.all() if t.ind_ativo), None)
        area = tcc.txt_area_interesse if tcc else ''
        turma = m.id_turma
        sugestoes = ranquear(area, turma.ano_letivo, turma.periodo_letivo, docentes)[:3] if area else []

        linhas.append({
            'id_aluno': m.id_aluno_id,
            'nome_aluno': m.id_aluno.get_full_name() or m.id_aluno.email,
            'curso_origem': m.id_curso_origem_aluno.sigla,
            'cod_turma': turma.cod_turma,
            'nivel_tcc': turma.ind_nivel_tcc,
            'id_tcc': tcc.pk if tcc else None,
            'area_interesse': area,
            'sugestoes': [
                {k: s[k] for k in ('id', 'nome', 'pontuacao', 'compatibilidade', 'qtd_orientandos', 'limite', 'acima_limite')}
                for s in sugestoes
            ],
        })
    return linhas
