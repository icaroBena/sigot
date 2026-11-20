"""UC_011 - Mural Digital de TCC2 (regras de negócio)."""

import io
import secrets
from pathlib import Path

from django.conf import settings
from django.db.models import Q
from PIL import Image, UnidentifiedImageError
from reportlab.graphics import renderSVG
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing

from tccs.models import TrabalhoTcc

from .models import MuralPublicacao


MSG01 = 'Seu trabalho de TCC2 foi publicado com sucesso no Mural Digital Institucional!'
MSG02 = 'Acesso restrito: A publicação no Mural Digital Institucional é exclusiva para trabalhos concluídos e aprovados de TCC2.'
MSG03 = 'Arquivo inválido: Envie imagens exclusivamente nos formatos .JPG ou .PNG com tamanho máximo de 5 MB.'

TAMANHO_MAX = 5 * 1024 * 1024
EXTENSOES = {'.jpg', '.jpeg', '.png'}
LADO_MAX = 2400  # px: suficiente para TV 4K e mantém o arquivo leve

# RN01 + decisão de escopo 8: TCC2, banca CONCLUIDA, aprovado (com ou sem ressalvas).
RESULTADOS_ELEGIVEIS = ('APROVADO', 'APROVADO_COM_RESSALVAS')


class ImagemInvalida(Exception):
    pass


def filtro_elegivel(prefixo=''):
    return Q(**{
        f'{prefixo}id_matricula__id_turma__ind_nivel_tcc': 'TCC2',
        f'{prefixo}bancas__status_banca': 'CONCLUIDA',
        f'{prefixo}bancas__ind_resultado__in': RESULTADOS_ELEGIVEIS,
    })


def tcc_elegivel_do_aluno(aluno):
    """TCC2 aprovado mais recente do aluno (ou None -> FE01 / MSG02)."""
    return (
        TrabalhoTcc.objects
        .filter(filtro_elegivel(), id_matricula__id_aluno=aluno, ind_ativo=True)
        .select_related('id_matricula__id_turma', 'id_matricula__id_curso_origem_aluno')
        .order_by('-id_matricula__id_turma__ano_letivo', '-id_matricula__id_turma__periodo_letivo')
        .distinct()
        .first()
    )


def publicacoes_visiveis(ano=None, periodo=None):
    """Query 8.2: só TCC2 aprovado e publicado (RN01)."""
    elegiveis = TrabalhoTcc.objects.filter(filtro_elegivel(), ind_ativo=True).values('pk')
    publicacoes = MuralPublicacao.objects.filter(ind_publicado=True, id_tcc__in=elegiveis)
    if ano and periodo:
        publicacoes = publicacoes.filter(
            id_tcc__id_matricula__id_turma__ano_letivo=ano,
            id_tcc__id_matricula__id_turma__periodo_letivo=periodo,
        )
    return publicacoes.select_related(
        'id_tcc__id_matricula__id_aluno',
        'id_tcc__id_matricula__id_curso_origem_aluno',
        'id_tcc__id_matricula__id_turma',
    )


def salvar_imagem(upload, tipo, id_tcc):
    """FE02: só JPG/PNG até 5 MB. A imagem é regravada (remove metadados/EXIF)."""
    if upload is None:
        raise ImagemInvalida(MSG03)
    extensao = Path(upload.name).suffix.lower()
    if extensao not in EXTENSOES or upload.size > TAMANHO_MAX:
        raise ImagemInvalida(MSG03)

    try:
        imagem = Image.open(upload)
        imagem.verify()  # arquivo íntegro?
        upload.seek(0)
        imagem = Image.open(upload)
        formato = imagem.format
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ImagemInvalida(MSG03)
    if formato not in ('JPEG', 'PNG'):
        raise ImagemInvalida(MSG03)

    imagem.thumbnail((LADO_MAX, LADO_MAX))
    saida = io.BytesIO()
    if formato == 'JPEG':
        imagem.convert('RGB').save(saida, 'JPEG', quality=88, optimize=True)
        sufixo = 'jpg'
    else:
        imagem.save(saida, 'PNG', optimize=True)
        sufixo = 'png'

    pasta = Path(settings.MEDIA_ROOT) / 'mural'
    pasta.mkdir(parents=True, exist_ok=True)
    nome = f'{tipo}_{id_tcc}_{secrets.token_hex(6)}.{sufixo}'
    (pasta / nome).write_bytes(saida.getvalue())
    return f'mural/{nome}'


def remover_arquivo(caminho):
    if caminho:
        (Path(settings.MEDIA_ROOT) / caminho).unlink(missing_ok=True)


def link_do_artigo(tcc):
    if tcc.cod_doi:
        return f'https://doi.org/{tcc.cod_doi}'
    return tcc.url_link_artigo or ''


def qr_svg(texto):
    """P4: QR Code (SVG) para o artigo/DOI, gerado com o ReportLab."""
    widget = QrCodeWidget(texto)
    x1, y1, x2, y2 = widget.getBounds()
    lado = 200
    desenho = Drawing(lado, lado, transform=[lado / (x2 - x1), 0, 0, lado / (y2 - y1), 0, 0])
    desenho.add(widget)
    return renderSVG.drawToString(desenho)
