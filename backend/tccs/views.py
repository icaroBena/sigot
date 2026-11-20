from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.auditoria import registrar
from core.exceptions import ErroDeRegra
from core.permissions import PERFIS_DOCENTES, tem_perfil
from turmas.models import Turma

from . import match, messages, services
from .models import TrabalhoTcc
from .serializers import (
    IndicarOrientadorSerializer,
    SubstituirOrientadorSerializer,
    TrabalhoTccSerializer,
    VinculoOrientacaoSerializer,
)


Usuario = get_user_model()


def perfis_do_usuario(usuario):
    return set(usuario.groups.values_list('name', flat=True))


def buscar_docente(id_docente, campo):
    """Docente inexistente é tratado como inativo (UC_004 FE02, MSG05)."""
    docente = (
        Usuario.objects
        .filter(pk=id_docente)
        .select_related('perfil_docente')
        .first()
    )
    if docente is None:
        raise ErroDeRegra(messages.VINC_MSG05, status_code=422, campo=campo)
    return docente


def tccs_visiveis(usuario):
    """RNF02 do UC_003: cada perfil só enxerga o que lhe cabe."""
    perfis = perfis_do_usuario(usuario)
    base = TrabalhoTcc.objects.select_related(
        'id_matricula__id_turma',
        'id_matricula__id_aluno',
        'id_matricula__id_curso_origem_aluno',
    )

    if 'COORDENADOR_CURSO' in perfis:
        return base

    filtro = Q(pk__in=[])
    if 'ALUNO' in perfis:
        filtro |= Q(id_matricula__id_aluno=usuario)
    if 'PROFESSOR_DISCIPLINA' in perfis:
        filtro |= Q(id_matricula__id_turma__id_docente_resp=usuario)
    if perfis & set(PERFIS_DOCENTES):
        filtro |= Q(vinculos__id_docente=usuario, vinculos__status_vinculo='ATIVO')

    return base.filter(filtro).distinct()


def exigir_dono(request, tcc):
    if tcc.id_matricula.id_aluno_id != request.user.id:
        raise PermissionDenied('Apenas o aluno autor pode alterar este TCC.')


def exigir_professor_da_turma(request, tcc):
    if tcc.turma.id_docente_resp_id != request.user.id:
        raise PermissionDenied(
            'Apenas o Professor da Disciplina responsável pela turma '
            'pode realizar esta operação.'
        )


def resposta_vinculo(vinculo, mensagem):
    """Inclui o alerta de sobrecarga (FA01, MSG02) quando houver."""
    dados = {'mensagem': mensagem, 'alerta_sobrecarga': None}
    if vinculo is not None and vinculo.ind_alerta_sobrecarga:
        dados['alerta_sobrecarga'] = messages.VINC_MSG02.format(
            LIMITE=services.limite_orientandos()
        )
    return dados


# ---------------------------------------------------------------
# UC_003
# ---------------------------------------------------------------

class TccListCreateView(generics.ListCreateAPIView):
    """GET: "Projetos da Turma" / "Meus orientandos". POST: FA1 (aluno)."""

    serializer_class = TrabalhoTccSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), tem_perfil('ALUNO')()]
        return super().get_permissions()

    def get_queryset(self):
        tccs = tccs_visiveis(self.request.user).filter(ind_ativo=True)

        id_turma = self.request.query_params.get('id_turma')
        if id_turma:
            tccs = tccs.filter(id_matricula__id_turma_id=id_turma)

        # ?papel=orientando: só os trabalhos em que sou orientador/coorientador.
        if self.request.query_params.get('papel') == 'orientando':
            tccs = tccs.filter(
                vinculos__id_docente=self.request.user,
                vinculos__status_vinculo='ATIVO',
            ).distinct()

        return tccs

    def create(self, request, *args, **kwargs):
        matricula = services.matricula_atual(request.user)
        if matricula is None:
            raise ErroDeRegra(messages.M_SEM_MATRICULA, status_code=422)

        if matricula.trabalhos.filter(ind_ativo=True).exists():
            raise ErroDeRegra(messages.M_TCC_JA_EXISTE, status_code=409)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        dados = dict(serializer.validated_data)
        orientador = buscar_docente(dados.pop('id_orientador'), 'id_orientador')
        id_coorientador = dados.pop('id_coorientador', None)
        coorientador = (
            buscar_docente(id_coorientador, 'id_coorientador')
            if id_coorientador else None
        )

        tcc, vinculo = services.criar_tcc(matricula, dados, orientador, coorientador)
        registrar(request.user, 'CRIACAO', 'TCC', tcc.pk)

        resposta = resposta_vinculo(vinculo, messages.TCC_M01)
        resposta['tcc'] = self.get_serializer(tcc).data
        return Response(resposta, status=status.HTTP_201_CREATED)


class MeuTccView(APIView):
    """Aba "Meu TCC": matrícula atual (nível herdado) + trabalho ativo."""

    permission_classes = [IsAuthenticated, tem_perfil('ALUNO')]

    def get(self, request):
        matricula = services.matricula_atual(request.user)
        if matricula is None:
            return Response({'matricula': None, 'tcc': None})

        turma = matricula.id_turma
        tcc = matricula.trabalhos.filter(ind_ativo=True).first()

        return Response({
            'matricula': {
                'id': matricula.pk,
                'id_turma': turma.pk,
                'cod_turma': turma.cod_turma,
                'ano_letivo': turma.ano_letivo,
                'periodo_letivo': turma.periodo_letivo,
                'nivel_tcc': turma.ind_nivel_tcc,
                'curso_origem': matricula.id_curso_origem_aluno.sigla,
            },
            'tcc': TrabalhoTccSerializer(tcc).data if tcc else None,
        })


class TccDetailView(generics.RetrieveUpdateAPIView):
    """GET: Fluxo Principal. PUT: FA2 (somente o aluno autor)."""

    serializer_class = TrabalhoTccSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'put', 'head', 'options']

    def get_queryset(self):
        return tccs_visiveis(self.request.user).filter(ind_ativo=True)

    def update(self, request, *args, **kwargs):
        tcc = self.get_object()
        exigir_dono(request, tcc)

        serializer = self.get_serializer(tcc, data=request.data)
        serializer.is_valid(raise_exception=True)

        dados = dict(serializer.validated_data)
        coorientador_enviado = 'id_coorientador' in dados
        id_coorientador = dados.pop('id_coorientador', None)

        with transaction.atomic():
            for campo, valor in dados.items():
                setattr(tcc, campo, valor)
            tcc.save()

            if coorientador_enviado:
                novo = (
                    buscar_docente(id_coorientador, 'id_coorientador')
                    if id_coorientador else None
                )
                services.trocar_coorientador(tcc, novo)

            registrar(request.user, 'EDICAO', 'TCC', tcc.pk)

        tcc.refresh_from_db()
        return Response({
            'mensagem': messages.TCC_M02,
            'tcc': self.get_serializer(tcc).data,
        })


class TccCancelarView(APIView):
    """FA3: exclusão lógica pelo aluno autor ou pelo Professor da Disciplina."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        tcc = get_object_or_404(tccs_visiveis(request.user), pk=pk, ind_ativo=True)

        eh_dono = tcc.id_matricula.id_aluno_id == request.user.id
        eh_professor = tcc.turma.id_docente_resp_id == request.user.id
        if not (eh_dono or eh_professor):
            raise PermissionDenied(
                'Apenas o aluno autor ou o Professor da Disciplina '
                'pode cancelar a proposta.'
            )

        services.cancelar_tcc(tcc)
        registrar(request.user, 'INATIVACAO', 'TCC', tcc.pk)

        return Response({'mensagem': messages.TCC_M04})


# ---------------------------------------------------------------
# UC_004
# ---------------------------------------------------------------

class OrientadoresAtivosView(APIView):
    """P2: docentes aptos com a carga atual (e ranking por afinidade).

    Query params opcionais:
    - area: área/tema do aluno; ordena por tags em comum e depois por
      menor carga (decisão de escopo 3). Sem área: ordem alfabética.
    - id_turma: período usado na contagem; para o aluno, padrão é a
      turma da matrícula atual.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        ano = periodo = None
        id_turma = request.query_params.get('id_turma')

        if id_turma:
            turma = Turma.objects.filter(pk=id_turma).first()
        else:
            matricula = services.matricula_atual(request.user)
            turma = matricula.id_turma if matricula else None

        if turma:
            ano, periodo = turma.ano_letivo, turma.periodo_letivo

        limite = services.limite_orientandos()
        cargas = dict(
            services.vinculos_orientador_ativos(ano, periodo)
            .values('id_docente')
            .annotate(total=Count('id'))
            .values_list('id_docente', 'total')
        )

        docentes = (
            Usuario.objects
            .filter(
                is_active=True,
                groups__name__in=PERFIS_DOCENTES,
                perfil_docente__isnull=False,
            )
            .exclude(perfil_docente__url_lattes='')
            .select_related('perfil_docente')
            .prefetch_related('areas_interesse')
            .distinct()
        )

        area = request.query_params.get('area', '')
        resultado = []
        for docente in docentes:
            tags = [a.nom_area_tag for a in docente.areas_interesse.all()]
            carga = cargas.get(docente.pk, 0)
            resultado.append({
                'id': docente.pk,
                'nome': docente.get_full_name() or docente.email,
                'email': docente.email,
                'titulacao': docente.perfil_docente.titulacao,
                'url_lattes': docente.perfil_docente.url_lattes,
                'linhas_pesquisa': docente.perfil_docente.txt_linhas_pesquisa,
                'areas': tags,
                'qtd_orientandos': carga,
                'limite': limite,
                'acima_limite': carga >= limite,  # RA01: amarelo, mas clicável
                'afinidade': services.calcular_afinidade(area, tags),
            })

        if area.strip():
            resultado.sort(key=lambda d: (-d['afinidade'], d['qtd_orientandos'], d['nome'].lower()))
        else:
            resultado.sort(key=lambda d: d['nome'].lower())

        return Response(resultado)


class MatchPainelView(APIView):
    """UC_005 FA01: GET /api/v1/match/painel/?area= (somente recomendação).

    - Aluno: área do seu TCC ativo (ou ?area=) e ranking de orientadores.
    - Docentes: ranking por ?area= (diretório) e a aba "Alunos sem orientador"
      com as 3 melhores sugestões para cada aluno.
    Nada é gravado: o vínculo continua sendo feito no UC_004.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        perfis = perfis_do_usuario(request.user)
        area = request.query_params.get('area', '').strip()
        ano = periodo = None
        tcc_ativo = None

        if 'ALUNO' in perfis:
            matricula = services.matricula_atual(request.user)
            if matricula:
                ano = matricula.id_turma.ano_letivo
                periodo = matricula.id_turma.periodo_letivo
                tcc_ativo = matricula.trabalhos.filter(ind_ativo=True).first()
                if not area and tcc_ativo:
                    area = tcc_ativo.txt_area_interesse

        orientador_atual = tcc_ativo.vinculo_ativo('ORIENTADOR') if tcc_ativo else None

        dados = {
            'area_utilizada': area,
            'tem_tcc': tcc_ativo is not None,
            'tem_orientador': orientador_atual is not None,
            'id_orientador_atual': orientador_atual.id_docente_id if orientador_atual else None,
            'recomendacoes': match.ranquear(area, ano, periodo),
            'alunos_sem_orientador': None,
        }

        if perfis & set(PERFIS_DOCENTES):
            dados['alunos_sem_orientador'] = match.alunos_sem_orientador(request.user, perfis)

        return Response(dados)


class VinculoOrientacaoView(APIView):
    """P3-P7: o aluno indica o orientador de um TCC que está sem orientador."""

    permission_classes = [IsAuthenticated, tem_perfil('ALUNO')]

    def post(self, request, pk):
        tcc = get_object_or_404(tccs_visiveis(request.user), pk=pk, ind_ativo=True)
        exigir_dono(request, tcc)

        if tcc.vinculo_ativo('ORIENTADOR'):
            raise ErroDeRegra(messages.M_JA_TEM_ORIENTADOR, status_code=409)

        serializer = IndicarOrientadorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        docente = buscar_docente(serializer.validated_data['id_orientador'], 'id_orientador')

        coorientador = tcc.vinculo_ativo('COORIENTADOR')
        if coorientador and coorientador.id_docente_id == docente.pk:
            raise ErroDeRegra(messages.TCC_M06, status_code=422, campo='id_orientador')

        with transaction.atomic():
            vinculo = services.vincular(tcc, docente, 'ORIENTADOR')
            registrar(request.user, 'CRIACAO', 'VINCULO_ORIENTACAO', vinculo.pk)

        resposta = resposta_vinculo(vinculo, messages.VINC_MSG01)
        resposta['vinculo'] = VinculoOrientacaoSerializer(vinculo).data
        return Response(resposta, status=status.HTTP_200_OK)


class SubstituirOrientadorView(APIView):
    """FA02: troca de orientador pelo Professor da Disciplina."""

    permission_classes = [IsAuthenticated, tem_perfil('PROFESSOR_DISCIPLINA')]

    def post(self, request, pk):
        tcc = get_object_or_404(TrabalhoTcc, pk=pk, ind_ativo=True)
        exigir_professor_da_turma(request, tcc)

        serializer = SubstituirOrientadorSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        novo = buscar_docente(serializer.validated_data['id_docente'], 'id_docente')
        vinculo = services.substituir_orientador(
            tcc,
            novo,
            serializer.validated_data['txt_motivo_troca'].strip(),
        )
        registrar(request.user, 'EDICAO', 'VINCULO_ORIENTACAO', vinculo.pk)

        resposta = resposta_vinculo(vinculo, messages.VINC_MSG03)
        resposta['vinculo'] = VinculoOrientacaoSerializer(vinculo).data
        return Response(resposta)
