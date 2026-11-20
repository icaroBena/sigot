"""UC_009: planilha digital, consolidação, documentos e avanço para TCC2."""

import hashlib
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auditoria import registrar
from core.permissions import tem_perfil

from . import defesa, messages
from .models import BancaDefesa, DocumentoEmitido
from .serializers import BancaDefesaSerializer
from .services import exigir_professor_da_turma
from .views import bancas_visiveis


def _dados_corpo(request):
    return request.data.get('notas', []), request.data.get('txt_parecer_avaliador')


# ---------------------------------------------------------------
# Planilha digital (P1-P4) — interno autenticado ou externo por link seguro
# ---------------------------------------------------------------

class PlanilhaView(APIView):
    """GET /api/v1/planilha/{token}/ (P2)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, token):
        return Response(defesa.dados_planilha(defesa.membro_por_token(token)))


class PlanilhaRascunhoView(APIView):
    """PUT /api/v1/planilha/{token}/rascunho/ (P3: auto-save)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def put(self, request, token):
        membro = defesa.membro_por_token(token)
        notas, parecer = _dados_corpo(request)
        defesa.salvar_rascunho(membro, notas, parecer)
        return Response(defesa.dados_planilha(membro))


class PlanilhaSubmeterView(APIView):
    """POST /api/v1/planilha/{token}/submeter/ (P4: ind_submetido = 1)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, token):
        membro = defesa.membro_por_token(token)
        notas, parecer = _dados_corpo(request)
        defesa.submeter(membro, notas, parecer)
        return Response({
            'mensagem': 'Avaliação individual submetida com sucesso.',
            'planilha': defesa.dados_planilha(membro),
        })


class MinhaPlanilhaView(APIView):
    """GET /api/v1/bancas/{id}/minha-planilha/: o membro interno obtém seu link."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        banca = get_object_or_404(BancaDefesa, pk=pk)
        membro = banca.membros.filter(id_docente_interno=request.user).first()
        if membro is None:
            return Response({'detail': messages.M_NAO_E_MEMBRO}, status=403)
        return Response({'token': membro.token_acesso})


class AvaliacaoIndividualView(APIView):
    """POST /api/v1/bancas/{id}/avaliacoes-individuais/ (P4, rota do UC para internos)."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        banca = get_object_or_404(BancaDefesa, pk=pk)
        membro = banca.membros.filter(id_docente_interno=request.user).first()
        if membro is None:
            return Response({'detail': messages.M_NAO_E_MEMBRO}, status=403)
        membro = defesa.membro_por_token(membro.token_acesso)
        notas, parecer = _dados_corpo(request)
        defesa.submeter(membro, notas, parecer)
        return Response({
            'mensagem': 'Avaliação individual submetida com sucesso.',
            'planilha': defesa.dados_planilha(membro),
        })


# ---------------------------------------------------------------
# Consolidação (P5-P8) e documentos
# ---------------------------------------------------------------

class ConsolidarBancaView(APIView):
    """POST /api/v1/bancas/{id}/consolidar/ (presidente da banca)."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        banca = get_object_or_404(BancaDefesa, pk=pk)
        defesa.exigir_presidente(request.user, banca)

        banca, ata = defesa.consolidar(banca, request.data.get('txt_ressalvas', ''))
        registrar(request.user, 'CONSOLIDACAO', 'BANCA', banca.pk)

        banca = bancas_visiveis(request.user).get(pk=banca.pk)
        return Response({
            'mensagem': messages.BANCA_AVAL_MSG01,
            'banca': BancaDefesaSerializer(banca, context={'request': request}).data,
            'cod_verificacao_ata': ata.cod_verificacao,
        })


def _arquivo_pdf(caminho_relativo, nome):
    caminho = Path(settings.MEDIA_ROOT) / caminho_relativo
    if not caminho_relativo or not caminho.is_file():
        raise Http404('Documento não encontrado.')
    return FileResponse(caminho.open('rb'), content_type='application/pdf', as_attachment=True, filename=nome)


class AtaPdfView(APIView):
    """GET /api/v1/bancas/{id}/ata/ (P8: download da Ata)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        banca = get_object_or_404(bancas_visiveis(request.user), pk=pk)
        ata = banca.documentos.filter(tp_documento='ATA').first()
        if ata is None:
            raise Http404('A Ata ainda não foi gerada.')
        return _arquivo_pdf(ata.arquivo, f'ata_avaliacao_{ata.cod_verificacao}.pdf')


class DeclaracaoPdfView(APIView):
    """GET /api/v1/bancas/{id}/declaracao/ (membro interno baixa a sua)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        doc = (
            DocumentoEmitido.objects
            .filter(id_banca_id=pk, tp_documento='DECLARACAO', id_membro_banca__id_docente_interno=request.user)
            .first()
        )
        if doc is None:
            raise Http404('Declaração não encontrada.')
        return _arquivo_pdf(doc.arquivo, f'declaracao_participacao_{doc.cod_verificacao}.pdf')


class VerificarDocumentoView(APIView):
    """Público: GET mostra os dados; POST com o arquivo confere o SHA-256."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def _documento(self, codigo):
        return get_object_or_404(
            DocumentoEmitido.objects.select_related(
                'id_banca__id_tcc__id_matricula__id_aluno', 'id_membro_banca', 'id_docente',
            ),
            cod_verificacao=codigo.strip().upper(),
        )

    def get(self, request, codigo):
        doc = self._documento(codigo)
        dados = {
            'cod_verificacao': doc.cod_verificacao,
            'tipo': doc.get_tp_documento_display(),
            'dt_emissao': doc.dt_emissao,
            'hash_sha256': doc.hash_sha256,
        }
        if doc.tp_documento == 'HISTORICO_BANCAS':  # UC_010 R05
            docente = doc.id_docente
            dados['participante'] = docente.get_full_name() or docente.email
            dados['resumo'] = doc.txt_resumo
            return Response(dados)

        banca = doc.id_banca
        dados.update({
            'aluno': banca.id_tcc.aluno.get_full_name() or banca.id_tcc.aluno.email,
            'titulo': banca.id_tcc.txt_titulo,
            'dt_defesa': banca.dt_defesa,
        })
        if doc.tp_documento == 'ATA':
            dados['vl_media_final'] = banca.vl_media_final
            dados['resultado'] = banca.get_ind_resultado_display()
        else:
            dados['participante'] = doc.id_membro_banca.nome
            dados['papel'] = doc.id_membro_banca.get_tp_papel_banca_display()
        return Response(dados)

    def post(self, request, codigo):
        doc = self._documento(codigo)
        arquivo = request.FILES.get('arquivo')
        if arquivo is None:
            return Response({'detail': 'Envie o arquivo PDF para conferência.'}, status=400)
        if arquivo.size > 10 * 1024 * 1024:
            return Response({'detail': 'Arquivo grande demais.'}, status=400)

        digest = hashlib.sha256()
        for parte in arquivo.chunks():
            digest.update(parte)
        return Response({'autentico': digest.hexdigest() == doc.hash_sha256})


# ---------------------------------------------------------------
# FA01: Encaminhar para TCC2
# ---------------------------------------------------------------

class EncaminharTcc2View(APIView):
    """POST /api/v1/bancas/{id}/encaminhar-tcc2/ (Professor da Disciplina)."""

    permission_classes = [IsAuthenticated, tem_perfil('PROFESSOR_DISCIPLINA')]

    def post(self, request, pk):
        banca = get_object_or_404(BancaDefesa, pk=pk)
        exigir_professor_da_turma(request.user, banca.id_tcc)

        transicao, aviso = defesa.encaminhar_tcc2(banca)
        registrar(request.user, 'ENCAMINHAMENTO_TCC2', 'BANCA', banca.pk)

        nota = f'{transicao.vl_nota_reproduzida:.2f}'.replace('.', ',')
        return Response({
            'mensagem': messages.BANCA_AVAL_MSG02.format(NOTA=nota),
            'aviso': aviso,
            'status_transicao': transicao.status_transicao,
            'ano_periodo_destino': transicao.ano_periodo_destino,
        })
