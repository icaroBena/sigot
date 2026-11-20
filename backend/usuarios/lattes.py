"""UC_005 P3-P6: importação do Currículo Lattes a partir do XML exportado.

O docente baixa o currículo na Plataforma Lattes (botão "XML", que gera um
.zip com curriculo.xml) e envia o arquivo ao SIGOT. Nada é buscado na
internet (decisão de escopo 4: entrada feita pelo próprio docente).

Segurança:
- defusedxml bloqueia DTD/entidades (XXE, "billion laughs");
- limites de tamanho para o arquivo enviado e para o XML descompactado.
"""

import io
import re
import zipfile
from collections import Counter

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException


TAMANHO_MAX_ARQUIVO = 5 * 1024 * 1024       # 5 MB enviados
TAMANHO_MAX_XML = 20 * 1024 * 1024          # 20 MB descompactados
MAX_ITENS = 10                               # artigos/projetos guardados no resumo

# Ordem de titulação para não "rebaixar" o que o docente já informou.
NIVEL_TITULACAO = {'Graduado': 1, 'Especialista': 2, 'Mestre': 3, 'Doutor': 4}

FORMACOES = [
    # (tag do Lattes, rótulo exibido, titulação correspondente)
    ('POS-DOUTORADO', 'Pós-Doutorado', 'Doutor'),
    ('LIVRE-DOCENCIA', 'Livre-Docência', 'Doutor'),
    ('DOUTORADO', 'Doutorado', 'Doutor'),
    ('MESTRADO', 'Mestrado', 'Mestre'),
    ('MESTRADO-PROFISSIONALIZANTE', 'Mestrado Profissional', 'Mestre'),
    ('ESPECIALIZACAO', 'Especialização', 'Especialista'),
    ('GRADUACAO', 'Graduação', 'Graduado'),
]


class ErroLattes(Exception):
    """Arquivo inválido, incompleto ou incompatível (mensagem para o usuário)."""


# ---------------------------------------------------------------
# Leitura do arquivo (.xml ou .zip)
# ---------------------------------------------------------------

def ler_arquivo(upload):
    if upload is None:
        raise ErroLattes('Selecione o arquivo XML (ou .zip) exportado da Plataforma Lattes.')

    if upload.size > TAMANHO_MAX_ARQUIVO:
        raise ErroLattes('O arquivo é maior que 5 MB.')

    conteudo = upload.read()

    if zipfile.is_zipfile(io.BytesIO(conteudo)):
        with zipfile.ZipFile(io.BytesIO(conteudo)) as pacote:
            xmls = [i for i in pacote.infolist() if i.filename.lower().endswith('.xml')]
            if not xmls:
                raise ErroLattes('O .zip não contém o arquivo curriculo.xml.')
            info = xmls[0]
            if info.file_size > TAMANHO_MAX_XML:
                raise ErroLattes('O XML dentro do .zip é grande demais.')
            with pacote.open(info) as arquivo:
                conteudo = arquivo.read(TAMANHO_MAX_XML + 1)
            if len(conteudo) > TAMANHO_MAX_XML:
                raise ErroLattes('O XML dentro do .zip é grande demais.')

    if not conteudo.lstrip().startswith(b'<'):
        raise ErroLattes('O arquivo enviado não é um XML.')

    return conteudo


# ---------------------------------------------------------------
# Extração
# ---------------------------------------------------------------

def _texto(valor):
    return ' '.join((valor or '').split())


def _ano(valor):
    valor = _texto(valor)
    return int(valor) if valor.isdigit() else None


def _formacao(dados_gerais):
    bloco = dados_gerais.find('FORMACAO-ACADEMICA-TITULACAO')
    if bloco is None:
        return [], ''

    itens = []
    melhor = ''
    for tag, rotulo, titulacao in FORMACOES:
        for el in bloco.findall(tag):
            ano = _ano(el.get('ANO-DE-CONCLUSAO'))
            status = _texto(el.get('STATUS-DO-CURSO')).upper()
            concluido = status == 'CONCLUIDO' or (not status and ano is not None)

            itens.append({
                'nivel': rotulo,
                'curso': _texto(el.get('NOME-CURSO')) or rotulo,
                'instituicao': _texto(el.get('NOME-INSTITUICAO')),
                'ano_conclusao': ano,
                'concluido': concluido,
            })

            if concluido and NIVEL_TITULACAO[titulacao] > NIVEL_TITULACAO.get(melhor, 0):
                melhor = titulacao

    return itens, melhor


def _areas(raiz):
    areas = []
    for el in raiz.iter('AREA-DE-ATUACAO'):
        for atributo in (
            'NOME-DA-AREA-DO-CONHECIMENTO',
            'NOME-DA-SUB-AREA-DO-CONHECIMENTO',
            'NOME-DA-ESPECIALIDADE',
        ):
            valor = _texto(el.get(atributo))
            if valor and len(valor) <= 80 and valor.lower() not in {a.lower() for a in areas}:
                areas.append(valor)
    return areas


def _linhas(raiz):
    linhas = []
    for el in raiz.iter('LINHA-DE-PESQUISA'):
        titulo = _texto(el.get('TITULO-DA-LINHA-DE-PESQUISA'))
        if titulo and titulo.lower() not in {l.lower() for l in linhas}:
            linhas.append(titulo)
    return linhas


def _artigos(raiz):
    artigos = []
    for el in raiz.iter('ARTIGO-PUBLICADO'):
        basicos = el.find('DADOS-BASICOS-DO-ARTIGO')
        if basicos is None:
            continue
        detalhes = el.find('DETALHAMENTO-DO-ARTIGO')
        titulo = _texto(basicos.get('TITULO-DO-ARTIGO'))
        if not titulo:
            continue
        artigos.append({
            'titulo': titulo,
            'ano': _ano(basicos.get('ANO-DO-ARTIGO')),
            'doi': _texto(basicos.get('DOI')),
            'periodico': _texto(detalhes.get('TITULO-DO-PERIODICO-OU-REVISTA')) if detalhes is not None else '',
        })
    artigos.sort(key=lambda a: a['ano'] or 0, reverse=True)
    return artigos


def _projetos(raiz):
    projetos = []
    vistos = set()
    for el in raiz.iter('PROJETO-DE-PESQUISA'):
        nome = _texto(el.get('NOME-DO-PROJETO'))
        natureza = _texto(el.get('NATUREZA')).upper()
        if not nome or (natureza and natureza != 'PESQUISA') or nome.lower() in vistos:
            continue
        vistos.add(nome.lower())
        projetos.append({
            'nome': nome,
            'ano_inicio': _ano(el.get('ANO-INICIO')),
            'ano_fim': _ano(el.get('ANO-FIM')),
            'situacao': _texto(el.get('SITUACAO')),
        })
    projetos.sort(key=lambda p: p['ano_inicio'] or 0, reverse=True)
    return projetos


def _palavras_chave(raiz):
    contagem = Counter()
    for el in raiz.iter('PALAVRAS-CHAVE'):
        for i in range(1, 7):
            palavra = _texto(el.get(f'PALAVRA-CHAVE-{i}'))
            if palavra and len(palavra) <= 80:
                contagem[palavra.lower()] += 1
    return [p for p, _ in contagem.most_common(15)]


def extrair(xml_bytes):
    """Converte o XML do Lattes num dicionário (sem gravar nada)."""
    try:
        raiz = ET.fromstring(xml_bytes, forbid_dtd=True)
    except DefusedXmlException:
        raise ErroLattes('O XML contém construções não permitidas (DTD/entidades).')
    except ET.ParseError:
        raise ErroLattes('O XML está corrompido ou mal formado.')

    if raiz.tag != 'CURRICULO-VITAE':
        raise ErroLattes('O arquivo não é um Currículo Lattes (elemento CURRICULO-VITAE ausente).')

    dados_gerais = raiz.find('DADOS-GERAIS')
    if dados_gerais is None:
        raise ErroLattes('O currículo está incompleto: faltam os DADOS-GERAIS.')

    id_lattes = _texto(raiz.get('NUMERO-IDENTIFICADOR'))
    if id_lattes and not re.fullmatch(r'\d{16}', id_lattes):
        raise ErroLattes('O identificador do currículo no arquivo é inválido.')

    formacao, titulacao = _formacao(dados_gerais)
    artigos = _artigos(raiz)
    projetos = _projetos(raiz)

    extraido = {
        'id_lattes': id_lattes,
        'nome': _texto(dados_gerais.get('NOME-COMPLETO')),
        'data_atualizacao': _texto(raiz.get('DATA-ATUALIZACAO')),
        'titulacao': titulacao,
        'formacao': formacao,
        'areas': _areas(raiz),
        'linhas_pesquisa': _linhas(raiz),
        'palavras_chave': _palavras_chave(raiz),
        'artigos': artigos[:MAX_ITENS],
        'total_artigos': len(artigos),
        'projetos': projetos[:MAX_ITENS],
        'total_projetos': len(projetos),
    }

    if not any([formacao, extraido['areas'], extraido['linhas_pesquisa'], artigos, projetos]):
        raise ErroLattes(
            'O currículo não tem formação, áreas de atuação, linhas de pesquisa, '
            'artigos nem projetos para importar.'
        )

    return extraido


# ---------------------------------------------------------------
# Mesclagem com o perfil (sem perder o que o docente já informou)
# ---------------------------------------------------------------

def propor_mudancas(perfil, areas_atuais, extraido):
    """Calcula o que mudaria no perfil. Nunca remove nada.

    - titulação: só preenche se vazia ou se a importada for mais alta;
      texto livre desconhecido digitado pelo docente é mantido.
    - Lattes: preenche se vazio; ID diferente do cadastrado -> incompatível.
    - áreas: acrescenta só as que ainda não existem (sem diferenciar maiúsculas).
    - linhas de pesquisa: acrescenta as novas que couberem nos 500 caracteres.
    """
    avisos = []

    # Lattes
    url_nova = f'https://lattes.cnpq.br/{extraido["id_lattes"]}' if extraido['id_lattes'] else ''
    if perfil.url_lattes and url_nova and perfil.url_lattes != url_nova:
        raise ErroLattes(
            'Este currículo pertence a outro Lattes '
            f'({extraido["id_lattes"]}), diferente do cadastrado no seu perfil.'
        )
    if not url_nova:
        avisos.append('O arquivo não traz o identificador Lattes; o link do perfil não foi alterado.')
    url_lattes = perfil.url_lattes or url_nova

    # Titulação
    atual = perfil.titulacao.strip()
    nova = extraido['titulacao']
    titulacao = atual
    if nova:
        if not atual:
            titulacao = nova
        elif atual in NIVEL_TITULACAO and NIVEL_TITULACAO[nova] > NIVEL_TITULACAO[atual]:
            titulacao = nova
        elif atual not in NIVEL_TITULACAO and atual.lower() != nova.lower():
            avisos.append(f'Titulação mantida como "{atual}" (o Lattes indica "{nova}").')

    # Áreas
    existentes = {a.lower() for a in areas_atuais}
    areas_novas = [a for a in extraido['areas'] if a.lower() not in existentes]

    # Linhas de pesquisa
    linhas_atual = perfil.txt_linhas_pesquisa.strip()
    linhas_novas = []
    resultado = linhas_atual
    for linha in extraido['linhas_pesquisa']:
        if linha.lower() in resultado.lower():
            continue
        candidato = f'{resultado}; {linha}' if resultado else linha
        if len(candidato) > 500:
            avisos.append('Algumas linhas de pesquisa não couberam no limite de 500 caracteres.')
            break
        resultado = candidato
        linhas_novas.append(linha)

    return {
        'titulacao': {'atual': atual, 'nova': titulacao, 'muda': titulacao != atual},
        'url_lattes': {'atual': perfil.url_lattes, 'nova': url_lattes, 'muda': url_lattes != perfil.url_lattes},
        'areas_novas': areas_novas,
        'linhas_novas': linhas_novas,
        'txt_linhas_pesquisa': resultado,
        'avisos': avisos,
    }


def resumo_para_perfil(extraido):
    """O que fica guardado em PerfilDocente.dados_lattes (perfil acadêmico)."""
    return {
        chave: extraido[chave]
        for chave in (
            'id_lattes', 'nome', 'data_atualizacao', 'formacao', 'palavras_chave',
            'artigos', 'total_artigos', 'projetos', 'total_projetos',
        )
    }
