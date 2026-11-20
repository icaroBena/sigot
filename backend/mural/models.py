from django.db import models

from tccs.models import TrabalhoTcc


class MuralPublicacao(models.Model):
    """UC_011 (tb_mural_publicacao): card do Mural Digital de TCC2.

    Os caminhos das imagens são relativos a MEDIA_ROOT; elas são servidas
    por uma view pública que só entrega imagens de publicações visíveis.
    """

    id_tcc = models.OneToOneField(TrabalhoTcc, on_delete=models.PROTECT, related_name='publicacao_mural')
    url_foto_aluno = models.CharField(max_length=255)
    url_imagem_banner = models.CharField(max_length=255)
    txt_resumo_mural = models.CharField(max_length=1500)
    ind_publicado = models.BooleanField(default=True)
    dt_publicacao = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tb_mural_publicacao'
        ordering = ['-dt_publicacao']

    def __str__(self):
        return f'Mural: {self.id_tcc}'
