from django.contrib.auth import get_user_model
from django.http import HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auditoria import registrar
from core.permissions import PERFIS_DOCENTES, tem_perfil

from . import painel, relatorios
from .services import painel_sobrecarga


Usuario = get_user_model()

MSG01 = 'Relatório gerencial gerado com sucesso! O download foi iniciado.'
MSG02 = 'Nenhum registro encontrado para os filtros de período e curso selecionados.'


def _int(valor):
    try:
        return int(valor) if valor not in (None, '') else None
    except (TypeError, ValueError):
        return None


class AlertasSobrecargaView(APIView):
    """GET /api/v1/dashboards/alertas-sobrecarga/ (UC_004 A1.4 / UC_010).

    - meus_alertas: sobrecarga do próprio docente (banner amarelo).
    - docentes_em_sobrecarga: para Professor da Disciplina (suas turmas) e
      Coordenador (todos); null para os demais perfis.
    Calculado a cada consulta, então sempre reflete a situação atual.
    """

    permission_classes = [IsAuthenticated, tem_perfil(*PERFIS_DOCENTES)]

    def get(self, request):
        return Response(painel_sobrecarga(request.user))


class ResumoDashboardView(APIView):
    """UC_010 P2: GET /api/v1/dashboards/resumo/?ano=&periodo=&visao=&id_curso="""

    permission_classes = [IsAuthenticated, tem_perfil(*PERFIS_DOCENTES)]

    def get(self, request):
        visoes = [v['codigo'] for v in painel.visoes_do_usuario(request.user)]
        visao = request.query_params.get('visao') or visoes[0]
        if visao not in visoes:  # RN01: só as visões do próprio perfil
            return Response({'detail': 'Visão não disponível para o seu perfil.'}, status=403)

        ano = _int(request.query_params.get('ano'))
        periodo = _int(request.query_params.get('periodo'))
        if not (ano and periodo):
            ano, periodo = painel.periodo_padrao()

        return Response(painel.resumo(
            request.user, visao, ano, periodo, _int(request.query_params.get('id_curso')),
        ))


class RelatorioBase(APIView):
    """FA01: escopo dos relatórios por perfil (RN01)."""

    permission_classes = [IsAuthenticated, tem_perfil(*PERFIS_DOCENTES)]

    def montar(self, request):
        perfis = set(request.user.groups.values_list('name', flat=True))
        p = request.query_params
        tipo = _int(p.get('tipo'))
        if tipo not in relatorios.TIPOS:
            return None, None, Response({'detail': 'Selecione o relatório gerencial (1 a 5).'}, status=400)

        gestor = perfis & {'PROFESSOR_DISCIPLINA', 'COORDENADOR_CURSO'}
        if tipo != 5 and not gestor:
            return None, None, Response({'detail': 'Relatório disponível para Professor da Disciplina e Coordenador.'}, status=403)

        filtros = relatorios.Filtros(
            ano=_int(p.get('ano')), periodo=_int(p.get('periodo')), id_curso=_int(p.get('id_curso')),
            ano_inicial=_int(p.get('ano_inicial')),
        )
        # Professor da Disciplina (sem ser coordenador): só as próprias turmas.
        if tipo != 5 and 'COORDENADOR_CURSO' not in perfis:
            filtros.turmas_do_professor = request.user.pk

        docente = request.user
        if tipo == 5:
            id_docente = _int(p.get('id_docente'))
            if id_docente and id_docente != request.user.pk:
                if not gestor:
                    return None, None, Response({'detail': 'Você só pode emitir o seu próprio histórico.'}, status=403)
                docente = Usuario.objects.filter(pk=id_docente).first()
                if docente is None:
                    return None, None, Response({'detail': 'Docente não encontrado.'}, status=404)
            filtros.id_docente = docente.pk

        return relatorios.gerar(tipo, filtros), (filtros, docente), None


class RelatorioDadosView(RelatorioBase):
    """GET /api/v1/relatorios/dados/: prévia em tela (e checagem do FE01)."""

    def get(self, request):
        dados, _, erro = self.montar(request)
        if erro:
            return erro
        dados['mensagem'] = MSG02 if not dados['linhas'] else ''
        return Response(dados)


class RelatorioExportarView(RelatorioBase):
    """GET /api/v1/relatorios/exportar/?tipo=&formato=pdf|csv (A1.4)."""

    def get(self, request):
        dados, contexto, erro = self.montar(request)
        if erro:
            return erro
        if not dados['linhas']:  # FE01: não exporta vazio
            return Response({'detail': MSG02}, status=422)

        filtros, docente = contexto
        nome_docente = (docente.get_full_name() or docente.email) if dados['tipo'] == 5 else None
        descricao = relatorios.descrever_filtros(filtros, nome_docente)
        base = f'relatorio_{dados["tipo"]:02d}'

        if request.query_params.get('formato') == 'csv':
            resposta = HttpResponse(relatorios.para_csv(dados), content_type='text/csv; charset=utf-8')
            resposta['Content-Disposition'] = f'attachment; filename="{base}.csv"'
        else:
            conteudo, codigo = relatorios.para_pdf(dados, descricao, docente)
            resposta = HttpResponse(conteudo, content_type='application/pdf')
            nome = f'{base}_{codigo}.pdf' if codigo else f'{base}.pdf'
            resposta['Content-Disposition'] = f'attachment; filename="{nome}"'

        resposta['X-Mensagem'] = 'MSG01'
        registrar(request.user, 'EXPORTACAO', f'RELATORIO_{dados["tipo"]:02d}', dados['tipo'])
        return resposta
