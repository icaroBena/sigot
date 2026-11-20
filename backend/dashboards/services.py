"""UC_010 (parte do UC_004 A1.4): alertas de sobrecarga docente nos painéis.

Não cria regra nova nem outro indicador:
- ponto de partida: vínculos ORIENTADOR ATIVOS com ind_alerta_sobrecarga = True
  (gravado pelo UC_004 no momento da vinculação);
- o alerta só é exibido se a carga ATUAL do docente no período, calculada pela
  função existente tccs.services.carga_orientador(), ainda estiver no limite
  ou acima. Se orientandos saírem e a carga cair, o alerta some sozinho.
"""

from tccs.models import VinculoOrientacao
from tccs.services import carga_orientador, limite_orientandos


MSG_ALERTA = (
    'Atenção: {QUEM} {QTD} orientandos ativos em {ANO}/{PERIODO}, '
    'atingindo ou ultrapassando o limite ideal de {LIMITE}. '
    'O vínculo é permitido; este aviso é apenas informativo.'
)


def _vinculos_marcados():
    return (
        VinculoOrientacao.objects
        .filter(
            tp_vinculo='ORIENTADOR',
            status_vinculo='ATIVO',
            ind_alerta_sobrecarga=True,
            id_tcc__ind_ativo=True,
        )
        .select_related('id_docente', 'id_tcc__id_matricula__id_turma')
    )


def alertas_ativos(vinculos=None, proprio=False):
    """Lista um alerta por (docente, período) cuja sobrecarga ainda existe."""
    if vinculos is None:
        vinculos = _vinculos_marcados()

    limite = limite_orientandos()
    vistos = set()
    alertas = []

    for vinculo in vinculos:
        turma = vinculo.id_tcc.id_matricula.id_turma
        chave = (vinculo.id_docente_id, turma.ano_letivo, turma.periodo_letivo)
        if chave in vistos:
            continue
        vistos.add(chave)

        docente = vinculo.id_docente
        carga = carga_orientador(docente, turma.ano_letivo, turma.periodo_letivo)
        if carga < limite:
            continue  # a condição deixou de existir

        nome = docente.get_full_name() or docente.email
        alertas.append({
            'id_docente': docente.pk,
            'nome_docente': nome,
            'email_docente': docente.email,
            'ano_letivo': turma.ano_letivo,
            'periodo_letivo': turma.periodo_letivo,
            'qtd_orientandos': carga,
            'limite': limite,
            'mensagem': MSG_ALERTA.format(
                QUEM='você possui' if proprio else f'{nome} possui',
                QTD=carga,
                ANO=turma.ano_letivo,
                PERIODO=turma.periodo_letivo,
                LIMITE=limite,
            ),
        })

    alertas.sort(key=lambda a: (-a['qtd_orientandos'], a['nome_docente'].lower()))
    return alertas


def painel_sobrecarga(usuario):
    perfis = set(usuario.groups.values_list('name', flat=True))
    marcados = _vinculos_marcados()

    # O próprio docente (qualquer perfil docente que oriente).
    meus = alertas_ativos(marcados.filter(id_docente=usuario), proprio=True)

    # Gestores (UC_004 A1.4): Professor da Disciplina e Coordenador.
    docentes = None
    if 'COORDENADOR_CURSO' in perfis:
        docentes = alertas_ativos(marcados)
    elif 'PROFESSOR_DISCIPLINA' in perfis:
        # Orientadores que têm orientandos nas turmas deste professor.
        ids = (
            marcados.model.objects
            .filter(
                tp_vinculo='ORIENTADOR',
                status_vinculo='ATIVO',
                id_tcc__ind_ativo=True,
                id_tcc__id_matricula__id_turma__id_docente_resp=usuario,
            )
            .values_list('id_docente', flat=True)
        )
        docentes = alertas_ativos(marcados.filter(id_docente__in=set(ids)))

    return {'meus_alertas': meus, 'docentes_em_sobrecarga': docentes}
