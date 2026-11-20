"""UC_011 - Mural Digital de TCC2."""

import mimetypes
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auditoria import registrar
from core.permissions import tem_perfil

from . import services
from .models import MuralPublicacao


def _int(valor):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


def card(publicacao, request=None):
    tcc = publicacao.id_tcc
    vinculo = tcc.vinculo_ativo('ORIENTADOR')
    orientador = vinculo.id_docente if vinculo else None
    turma = tcc.id_matricula.id_turma
    base = '/api/v1/mural/publicacoes'
    link = services.link_do_artigo(tcc)
    return {
        'id': publicacao.pk,
        'titulo': tcc.txt_titulo,
        'subtitulo': tcc.txt_subtitulo,
        'autor': tcc.aluno.get_full_name() or tcc.aluno.email,
        'curso': tcc.id_matricula.id_curso_origem_aluno.sigla,
        'curso_nome': tcc.id_matricula.id_curso_origem_aluno.nome,
        'orientador': (orientador.get_full_name() or orientador.email) if orientador else '',
        'resumo': publicacao.txt_resumo_mural,
        'periodo': f'{turma.ano_letivo}/{turma.periodo_letivo}',
        'url_foto': f'{base}/{publicacao.pk}/foto/',
        'url_banner': f'{base}/{publicacao.pk}/banner/',
        'link_artigo': link,
        'url_qr': f'{base}/{publicacao.pk}/qr/' if link else '',
        'ind_publicado': publicacao.ind_publicado,
        'dt_publicacao': publicacao.dt_publicacao,
    }


class TrabalhosTcc2View(APIView):
    """P2/P3: GET /api/v1/mural/trabalhos-tcc2/?periodo=AAAA/P (público)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        ano = periodo = None
        filtro = request.query_params.get('periodo', '')
        if '/' in filtro:
            ano, periodo = (_int(p) for p in filtro.split('/', 1))
        return Response([card(p) for p in services.publicacoes_visiveis(ano, periodo)])


class ArquivoPublicoView(APIView):
    """Imagens e QR do card. Só entrega se a publicação estiver visível (RN01)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, pk, tipo):
        publicacao = services.publicacoes_visiveis().filter(pk=pk).first()
        if publicacao is None:
            raise Http404()

        if tipo == 'qr':
            link = services.link_do_artigo(publicacao.id_tcc)
            if not link:
                raise Http404()
            resposta = HttpResponse(services.qr_svg(link), content_type='image/svg+xml')
        else:
            caminho = publicacao.url_foto_aluno if tipo == 'foto' else publicacao.url_imagem_banner
            arquivo = Path(settings.MEDIA_ROOT) / caminho
            if not arquivo.is_file():
                raise Http404()
            tipo_mime = mimetypes.guess_type(arquivo.name)[0] or 'application/octet-stream'
            resposta = FileResponse(arquivo.open('rb'), content_type=tipo_mime)

        resposta['Cache-Control'] = 'public, max-age=1800'  # TVs guardam em cache
        return resposta


class MinhaPublicacaoView(APIView):
    """FA01: aluno aprovado em TCC2 publica/atualiza o seu card."""

    permission_classes = [IsAuthenticated, tem_perfil('ALUNO')]

    def _tcc(self, request):
        tcc = services.tcc_elegivel_do_aluno(request.user)
        if tcc is None:
            return None, Response({'detail': services.MSG02}, status=403)  # FE01
        return tcc, None

    def get(self, request):
        tcc, erro = self._tcc(request)
        if erro:
            return erro
        publicacao = MuralPublicacao.objects.filter(id_tcc=tcc).first()
        vinculo = tcc.vinculo_ativo('ORIENTADOR')
        return Response({
            # A1.2: dados já cadastrados no UC_003 (somente leitura)
            'titulo': tcc.txt_titulo,
            'subtitulo': tcc.txt_subtitulo,
            'curso': tcc.id_matricula.id_curso_origem_aluno.nome,
            'orientador': (vinculo.id_docente.get_full_name() or vinculo.id_docente.email) if vinculo else '',
            # resumo pré-carregado do TCC (UC_003) na primeira vez
            'txt_resumo_mural': publicacao.txt_resumo_mural if publicacao else tcc.txt_resumo,
            'publicacao': card(publicacao) if publicacao else None,
        })

    def post(self, request):
        tcc, erro = self._tcc(request)
        if erro:
            return erro

        resumo = (request.data.get('txt_resumo_mural') or '').strip()
        if not resumo:
            return Response({'txt_resumo_mural': ['Insira o resumo técnico do seu TCC2.']}, status=400)
        if len(resumo) > 1500:
            return Response({'txt_resumo_mural': ['O resumo deve ter no máximo 1500 caracteres.']}, status=400)

        publicacao = MuralPublicacao.objects.filter(id_tcc=tcc).first()
        foto = request.FILES.get('foto')
        banner = request.FILES.get('banner')
        if publicacao is None and (foto is None or banner is None):
            return Response({'detail': 'Envie a foto e o banner para a primeira publicação.'}, status=400)

        novos = {}
        try:
            if foto:
                novos['url_foto_aluno'] = services.salvar_imagem(foto, 'foto', tcc.pk)
            if banner:
                novos['url_imagem_banner'] = services.salvar_imagem(banner, 'banner', tcc.pk)
        except services.ImagemInvalida as erro:  # FE02 / MSG03
            for caminho in novos.values():
                services.remover_arquivo(caminho)
            return Response({'detail': str(erro)}, status=400)

        with transaction.atomic():
            antigos = []
            if publicacao is None:
                publicacao = MuralPublicacao(id_tcc=tcc)
            else:
                antigos = [getattr(publicacao, campo) for campo in novos]
            for campo, valor in novos.items():
                setattr(publicacao, campo, valor)
            publicacao.txt_resumo_mural = resumo
            publicacao.ind_publicado = True
            publicacao.save()
            registrar(request.user, 'PUBLICACAO', 'MURAL', publicacao.pk)

        for caminho in antigos:
            services.remover_arquivo(caminho)

        return Response({'mensagem': services.MSG01, 'publicacao': card(publicacao)})


class ModeracaoView(APIView):
    """Professor da Disciplina: publicações das suas turmas (inclusive ocultas)."""

    permission_classes = [IsAuthenticated, tem_perfil('PROFESSOR_DISCIPLINA')]

    def get(self, request):
        publicacoes = MuralPublicacao.objects.filter(
            id_tcc__id_matricula__id_turma__id_docente_resp=request.user,
        ).select_related('id_tcc__id_matricula__id_aluno', 'id_tcc__id_matricula__id_curso_origem_aluno', 'id_tcc__id_matricula__id_turma')
        return Response([card(p) for p in publicacoes])

    def post(self, request, pk):
        publicacao = get_object_or_404(
            MuralPublicacao, pk=pk, id_tcc__id_matricula__id_turma__id_docente_resp=request.user,
        )
        publicacao.ind_publicado = bool(request.data.get('ind_publicado'))
        publicacao.save(update_fields=['ind_publicado'])
        registrar(request.user, 'MODERACAO', 'MURAL', publicacao.pk)
        return Response({'publicacao': card(publicacao)})


class PreviaArquivoView(APIView):
    """Prévia das imagens para o próprio aluno e o professor (mesmo se oculta)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk, tipo):
        publicacao = get_object_or_404(MuralPublicacao, pk=pk)
        tcc = publicacao.id_tcc
        if request.user.pk not in (tcc.id_matricula.id_aluno_id, tcc.id_matricula.id_turma.id_docente_resp_id):
            raise Http404()
        caminho = publicacao.url_foto_aluno if tipo == 'foto' else publicacao.url_imagem_banner
        arquivo = Path(settings.MEDIA_ROOT) / caminho
        if not arquivo.is_file():
            raise Http404()
        return FileResponse(arquivo.open('rb'), content_type=mimetypes.guess_type(arquivo.name)[0] or 'image/jpeg')
