import io
import zipfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from tccs import match
from tccs.models import TrabalhoTcc, VinculoOrientacao
from tccs.tests import BaseTcc, criar_docente, criar_usuario

from . import lattes, messages
from .models import DocenteAreaInteresse, PerfilDocente


ID_LATTES = '1234567890123456'

# Mesmas tags/atributos do XML exportado pela Plataforma Lattes.
XML_LATTES = f"""<?xml version="1.0" encoding="ISO-8859-1" standalone="no" ?>
<CURRICULO-VITAE SISTEMA-ORIGEM-XML="LATTES_OFFLINE" NUMERO-IDENTIFICADOR="{ID_LATTES}" DATA-ATUALIZACAO="10102026">
  <DADOS-GERAIS NOME-COMPLETO="Ana Paula Souza">
    <FORMACAO-ACADEMICA-TITULACAO>
      <GRADUACAO NOME-CURSO="Ciência da Computação" NOME-INSTITUICAO="UFAM" ANO-DE-CONCLUSAO="2008" STATUS-DO-CURSO="CONCLUIDO"/>
      <MESTRADO NOME-CURSO="Informática" NOME-INSTITUICAO="UFAM" ANO-DE-CONCLUSAO="2011" STATUS-DO-CURSO="CONCLUIDO"/>
      <DOUTORADO NOME-CURSO="Engenharia de Software" NOME-INSTITUICAO="USP" ANO-DE-CONCLUSAO="" STATUS-DO-CURSO="EM_ANDAMENTO"/>
    </FORMACAO-ACADEMICA-TITULACAO>
    <ATUACOES-PROFISSIONAIS>
      <ATUACAO-PROFISSIONAL NOME-INSTITUICAO="UEA">
        <ATIVIDADES-DE-PESQUISA-E-DESENVOLVIMENTO>
          <PESQUISA-E-DESENVOLVIMENTO>
            <LINHA-DE-PESQUISA TITULO-DA-LINHA-DE-PESQUISA="Qualidade de Software"/>
          </PESQUISA-E-DESENVOLVIMENTO>
        </ATIVIDADES-DE-PESQUISA-E-DESENVOLVIMENTO>
        <ATIVIDADES-DE-PARTICIPACAO-EM-PROJETO>
          <PARTICIPACAO-EM-PROJETO>
            <PROJETO-DE-PESQUISA NOME-DO-PROJETO="Testes automatizados em sistemas web" ANO-INICIO="2024" ANO-FIM="" NATUREZA="PESQUISA" SITUACAO="EM_ANDAMENTO"/>
            <PROJETO-DE-PESQUISA NOME-DO-PROJETO="Curso de extensão" ANO-INICIO="2023" NATUREZA="EXTENSAO"/>
          </PARTICIPACAO-EM-PROJETO>
        </ATIVIDADES-DE-PARTICIPACAO-EM-PROJETO>
      </ATUACAO-PROFISSIONAL>
    </ATUACOES-PROFISSIONAIS>
    <AREAS-DE-ATUACAO>
      <AREA-DE-ATUACAO NOME-GRANDE-AREA-DO-CONHECIMENTO="CIENCIAS_EXATAS_E_DA_TERRA" NOME-DA-AREA-DO-CONHECIMENTO="Ciência da Computação" NOME-DA-SUB-AREA-DO-CONHECIMENTO="Engenharia de Software" NOME-DA-ESPECIALIDADE=""/>
      <AREA-DE-ATUACAO NOME-DA-AREA-DO-CONHECIMENTO="Ciência da Computação" NOME-DA-SUB-AREA-DO-CONHECIMENTO="Inteligência Artificial" NOME-DA-ESPECIALIDADE="Aprendizado de Máquina"/>
    </AREAS-DE-ATUACAO>
  </DADOS-GERAIS>
  <PRODUCAO-BIBLIOGRAFICA>
    <ARTIGOS-PUBLICADOS>
      <ARTIGO-PUBLICADO>
        <DADOS-BASICOS-DO-ARTIGO TITULO-DO-ARTIGO="Testes em microsserviços" ANO-DO-ARTIGO="2025" DOI="10.1000/xyz"/>
        <DETALHAMENTO-DO-ARTIGO TITULO-DO-PERIODICO-OU-REVISTA="Revista de Software"/>
        <PALAVRAS-CHAVE PALAVRA-CHAVE-1="Testes de Software" PALAVRA-CHAVE-2="Microsserviços"/>
      </ARTIGO-PUBLICADO>
      <ARTIGO-PUBLICADO>
        <DADOS-BASICOS-DO-ARTIGO TITULO-DO-ARTIGO="Ensino de programação" ANO-DO-ARTIGO="2020"/>
      </ARTIGO-PUBLICADO>
    </ARTIGOS-PUBLICADOS>
  </PRODUCAO-BIBLIOGRAFICA>
</CURRICULO-VITAE>
""".encode('iso-8859-1')


def arquivo(conteudo=XML_LATTES, nome='curriculo.xml'):
    return SimpleUploadedFile(nome, conteudo, content_type='application/xml')


def zipado(conteudo=XML_LATTES):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as pacote:
        pacote.writestr('curriculo.xml', conteudo)
    return SimpleUploadedFile('lattes.zip', buffer.getvalue(), content_type='application/zip')


class ExtracaoLattesTests(APITestCase):
    def test_extrai_dados_do_xml(self):
        dados = lattes.extrair(XML_LATTES)

        self.assertEqual(dados['id_lattes'], ID_LATTES)
        self.assertEqual(dados['nome'], 'Ana Paula Souza')
        # Doutorado em andamento não conta: a titulação é Mestre.
        self.assertEqual(dados['titulacao'], 'Mestre')
        self.assertEqual(len(dados['formacao']), 3)
        self.assertIn('Engenharia de Software', dados['areas'])
        self.assertIn('Aprendizado de Máquina', dados['areas'])
        self.assertEqual(dados['areas'].count('Ciência da Computação'), 1)  # sem duplicar
        self.assertEqual(dados['linhas_pesquisa'], ['Qualidade de Software'])
        self.assertEqual(dados['total_artigos'], 2)
        self.assertEqual(dados['artigos'][0]['ano'], 2025)  # mais recente primeiro
        self.assertEqual([p['nome'] for p in dados['projetos']], ['Testes automatizados em sistemas web'])
        self.assertIn('testes de software', dados['palavras_chave'])

    def test_xml_mal_formado(self):
        with self.assertRaisesMessage(lattes.ErroLattes, 'mal formado'):
            lattes.extrair(b'<CURRICULO-VITAE><DADOS-GERAIS>')

    def test_xml_que_nao_e_lattes(self):
        with self.assertRaisesMessage(lattes.ErroLattes, 'não é um Currículo Lattes'):
            lattes.extrair(b'<?xml version="1.0"?><nota><para>x</para></nota>')

    def test_xml_incompleto_sem_dados_gerais(self):
        with self.assertRaisesMessage(lattes.ErroLattes, 'DADOS-GERAIS'):
            lattes.extrair(f'<CURRICULO-VITAE NUMERO-IDENTIFICADOR="{ID_LATTES}"/>'.encode())

    def test_xml_sem_nada_para_importar(self):
        xml = f'<CURRICULO-VITAE NUMERO-IDENTIFICADOR="{ID_LATTES}"><DADOS-GERAIS NOME-COMPLETO="X"/></CURRICULO-VITAE>'
        with self.assertRaisesMessage(lattes.ErroLattes, 'não tem formação'):
            lattes.extrair(xml.encode())

    def test_xml_com_entidades_e_bloqueado(self):
        bomba = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><CURRICULO-VITAE>&a;</CURRICULO-VITAE>'
        with self.assertRaisesMessage(lattes.ErroLattes, 'não permitidas'):
            lattes.extrair(bomba)


class ImportacaoLattesTests(APITestCase):
    def setUp(self):
        self.docente = criar_usuario('doc@uea.edu.br', 'ORIENTADOR', first_name='Ana')
        self.client.force_authenticate(self.docente)

    def previa(self, upload):
        return self.client.post(reverse('docente-lattes-previa'), {'arquivo': upload}, format='multipart')

    def confirmar(self, upload, **extra):
        return self.client.post(
            reverse('docente-lattes-confirmar'), {'arquivo': upload, **extra}, format='multipart',
        )

    def test_previa_nao_grava_nada(self):
        resposta = self.previa(arquivo())

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['extraido']['nome'], 'Ana Paula Souza')
        self.assertIn('Engenharia de Software', resposta.data['mudancas']['areas_novas'])
        self.assertFalse(DocenteAreaInteresse.objects.exists())
        self.assertEqual(PerfilDocente.objects.get(id_docente=self.docente).url_lattes, '')

    def test_previa_aceita_zip_exportado_pelo_lattes(self):
        self.assertEqual(self.previa(zipado()).status_code, status.HTTP_200_OK)

    def test_confirma_importacao_em_perfil_vazio(self):
        resposta = self.confirmar(arquivo())

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data['mensagem'], messages.PERFIL_MSG01)
        perfil = PerfilDocente.objects.get(id_docente=self.docente)
        self.assertEqual(perfil.url_lattes, f'https://lattes.cnpq.br/{ID_LATTES}')
        self.assertEqual(perfil.titulacao, 'Mestre')
        self.assertEqual(perfil.txt_linhas_pesquisa, 'Qualidade de Software')
        self.assertEqual(perfil.dados_lattes['total_artigos'], 2)
        self.assertIsNotNone(perfil.dt_importacao_lattes)
        self.assertEqual(DocenteAreaInteresse.objects.filter(id_docente=self.docente).count(), 4)

    def test_importacao_nao_apaga_nem_rebaixa_dados_existentes(self):
        PerfilDocente.objects.create(
            id_docente=self.docente, titulacao='Doutor',
            url_lattes=f'https://lattes.cnpq.br/{ID_LATTES}',
            txt_linhas_pesquisa='Governança de TI',
        )
        DocenteAreaInteresse.objects.create(id_docente=self.docente, nom_area_tag='Governança de TI')
        DocenteAreaInteresse.objects.create(id_docente=self.docente, nom_area_tag='engenharia de software')

        self.assertEqual(self.confirmar(arquivo()).status_code, status.HTTP_200_OK)

        perfil = PerfilDocente.objects.get(id_docente=self.docente)
        self.assertEqual(perfil.titulacao, 'Doutor')  # não rebaixa para Mestre
        self.assertEqual(perfil.txt_linhas_pesquisa, 'Governança de TI; Qualidade de Software')
        tags = set(DocenteAreaInteresse.objects.filter(id_docente=self.docente).values_list('nom_area_tag', flat=True))
        self.assertIn('Governança de TI', tags)  # manual preservada
        self.assertIn('engenharia de software', tags)  # não duplica com outra caixa
        self.assertNotIn('Engenharia de Software', tags)

    def test_importacao_com_selecao_de_areas(self):
        self.confirmar(arquivo(), areas='["Aprendizado de Máquina"]')

        tags = list(DocenteAreaInteresse.objects.filter(id_docente=self.docente).values_list('nom_area_tag', flat=True))
        self.assertEqual(tags, ['Aprendizado de Máquina'])

    def test_curriculo_de_outra_pessoa_e_recusado(self):
        PerfilDocente.objects.create(id_docente=self.docente, url_lattes='https://lattes.cnpq.br/9999999999999999')

        resposta = self.confirmar(arquivo())

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.PERFIL_MSG02)
        self.assertIn('outro Lattes', resposta.data['motivo'])
        self.assertFalse(DocenteAreaInteresse.objects.exists())

    def test_arquivo_invalido_retorna_msg02_com_motivo(self):
        resposta = self.previa(arquivo(b'isto nao e xml', 'x.xml'))

        self.assertEqual(resposta.status_code, 422)
        self.assertEqual(resposta.data['detail'], messages.PERFIL_MSG02)
        self.assertIn('não é um XML', resposta.data['motivo'])

    def test_sem_arquivo(self):
        resposta = self.client.post(reverse('docente-lattes-previa'), {}, format='multipart')
        self.assertEqual(resposta.status_code, 422)

    def test_aluno_nao_importa(self):
        self.client.force_authenticate(criar_usuario('al@uea.edu.br', 'ALUNO'))
        self.assertEqual(self.previa(arquivo()).status_code, status.HTTP_403_FORBIDDEN)

    def test_edicao_manual_continua_funcionando_depois_da_importacao(self):
        self.confirmar(arquivo())
        resposta = self.client.put(reverse('docente-perfil'), {
            'titulacao': 'Doutor', 'url_lattes': ID_LATTES,
            'txt_linhas_pesquisa': '', 'areas': ['IA'],
        }, format='json')

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        # O resumo do Lattes continua guardado.
        self.assertEqual(PerfilDocente.objects.get(id_docente=self.docente).dados_lattes['total_artigos'], 2)


class PontuacaoMatchTests(APITestCase):
    def test_tag_exata_vale_mais_que_parcial(self):
        exata, _ = match.pontuar('Engenharia de Software', ['Engenharia de Software'], '', [])
        parcial, _ = match.pontuar('Engenharia de Software aplicada', ['Engenharia de Software'], '', [])
        self.assertGreater(exata, parcial)
        self.assertGreater(parcial, 0)

    def test_sem_relacao_da_zero(self):
        self.assertEqual(match.pontuar('Redes de Computadores', ['Banco de Dados'], 'Mineração', [])[0], 0)

    def test_linhas_e_palavras_chave_contam(self):
        pontos, termos = match.pontuar(
            'Testes automatizados', [], 'Qualidade e testes de software', ['testes automatizados'],
        )
        self.assertGreater(pontos, 0)
        self.assertIn('testes', termos)

    def test_ignora_acentos_e_maiusculas(self):
        self.assertEqual(match.pontuar('INTELIGENCIA ARTIFICIAL', ['Inteligência Artificial'], '', [])[0], 40)

    def test_pontuacao_maxima_e_100(self):
        tags = [f'tag{i}' for i in range(5)]
        self.assertEqual(match.pontuar(', '.join(tags), tags, '', [])[0], 100)


class PainelMatchTests(BaseTcc):
    """UC_005 FA01: ranking por compatibilidade, sem vincular ninguém."""

    def setUp(self):
        self.url = reverse('match-painel')
        # Bruno: Redes (BaseTcc). Ana: Engenharia de Software. Carla: sem Lattes.
        self.terceiro = criar_docente('ori5@uea.edu.br', 'Elisa', areas=['Engenharia de Software'])

    def test_aluno_ve_ranking_por_compatibilidade_e_carga(self):
        # Ana e Elisa empatam em afinidade; Ana tem 1 orientando -> Elisa primeiro.
        outro = TrabalhoTcc.objects.create(
            id_matricula=self.matricula, txt_titulo='X', txt_area_interesse='Y', tp_modalidade='MONOGRAFIA',
            ind_ativo=False,
        )
        VinculoOrientacao.objects.create(id_tcc=outro, id_docente=self.orientador, tp_vinculo='ORIENTADOR')
        outro.ind_ativo = True
        outro.save()

        self.client.force_authenticate(self.outro_aluno)
        dados = self.client.get(self.url, {'area': 'Engenharia de Software'}).data

        nomes = [d['nome'] for d in dados['recomendacoes']]
        self.assertEqual(nomes[:2], ['Elisa', 'Ana'])
        self.assertEqual(nomes[-1], 'Bruno')
        self.assertNotIn('Carla', nomes)  # sem Lattes (decisão 4)
        self.assertEqual(dados['recomendacoes'][0]['compatibilidade'], 'MEDIA')
        self.assertEqual(dados['recomendacoes'][-1]['compatibilidade'], 'NENHUMA')
        self.assertIsNone(dados['alunos_sem_orientador'])

    def test_usa_area_do_tcc_do_aluno(self):
        TrabalhoTcc.objects.create(
            id_matricula=self.matricula, txt_titulo='T', txt_area_interesse='Redes de Computadores',
            tp_modalidade='MONOGRAFIA',
        )
        self.client.force_authenticate(self.aluno)

        dados = self.client.get(self.url).data

        self.assertEqual(dados['area_utilizada'], 'Redes de Computadores')
        self.assertEqual(dados['recomendacoes'][0]['nome'], 'Bruno')
        self.assertTrue(dados['tem_tcc'])
        self.assertFalse(dados['tem_orientador'])

    def test_painel_nao_cria_vinculo(self):
        self.client.force_authenticate(self.aluno)
        self.client.get(self.url, {'area': 'Engenharia de Software'})
        self.assertFalse(VinculoOrientacao.objects.exists())

    def test_professor_ve_alunos_sem_orientador_com_sugestoes(self):
        TrabalhoTcc.objects.create(
            id_matricula=self.matricula, txt_titulo='T', txt_area_interesse='Redes de Computadores',
            tp_modalidade='MONOGRAFIA',
        )
        self.client.force_authenticate(self.professor)

        linhas = self.client.get(self.url).data['alunos_sem_orientador']

        self.assertEqual(len(linhas), 1)
        self.assertEqual(linhas[0]['nome_aluno'], 'Davi')
        self.assertEqual(linhas[0]['sugestoes'][0]['nome'], 'Bruno')
        self.assertLessEqual(len(linhas[0]['sugestoes']), 3)

    def test_aluno_com_orientador_sai_da_lista(self):
        tcc = TrabalhoTcc.objects.create(
            id_matricula=self.matricula, txt_titulo='T', txt_area_interesse='Redes', tp_modalidade='MONOGRAFIA',
        )
        VinculoOrientacao.objects.create(id_tcc=tcc, id_docente=self.outro_docente, tp_vinculo='ORIENTADOR')
        self.client.force_authenticate(self.professor)

        self.assertEqual(self.client.get(self.url).data['alunos_sem_orientador'], [])

    def test_perfil_academico_publico(self):
        PerfilDocente.objects.filter(id_docente=self.orientador).update(
            dados_lattes={'formacao': [{'nivel': 'Doutorado'}], 'total_artigos': 3, 'artigos': [], 'projetos': []},
        )
        self.client.force_authenticate(self.aluno)

        dados = self.client.get(reverse('docente-perfil-academico', kwargs={'pk': self.orientador.pk})).data

        self.assertEqual(dados['nome'], 'Ana')
        self.assertEqual(dados['areas'], ['Engenharia de Software'])
        self.assertEqual(dados['total_artigos'], 3)
