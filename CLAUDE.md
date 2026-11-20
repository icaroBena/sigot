# SIGOT – Sistema de Governança de TCC (UEA/EST)

Projeto da disciplina de Engenharia de Software, equipe de 4 pessoas.
Monorepo: `backend/` (Django REST Framework) e `frontend/` (React + TypeScript + Vite).
Desenvolvimento no Windows, com VS Code e PowerShell.

## Como trabalhar comigo

- Responda sempre em português. Sou iniciante: explique o porquê em poucas linhas.
- Trabalhe passo a passo. Ao fim de cada etapa, pare e espere eu responder "feito".
- Antes de alterar um arquivo, leia o código atual dele. Não presuma que pastas, arquivos, funções ou campos existem: confira no repositório.
- **O código do repositório é a fonte da verdade.** O guia em `docs/` descreve o que foi planejado, mas o código real é diferente em vários pontos (veja "Diferenças conhecidas" abaixo).
- Preserve o que já funciona. Se surgir um erro, resolva-o antes de continuar.
- Programação apenas. Quando algo for de documentação, só aponte o que o time deve atualizar.
- Ao terminar cada caso de uso: testes automatizados (APITestCase), checklist de teste manual e commit.

## Documentos de referência (em `docs/`)

- `UC_001` a `UC_011`: especificações dos casos de uso (mensagens exatas, regras, fluxos).
- `Requisitos.pdf` e `Cronograma.pdf`.
- `Guia de Início do SIGOT` (seções 1 a 20): o código planejado. Use como referência, não como cópia.

## Stack

- Backend: Python 3.12, Django, Django REST Framework, PostgreSQL, JWT (simplejwt), drf-spectacular, django-filter, WeasyPrint (PDFs).
- Frontend: React, TypeScript, Vite, react-bootstrap, axios, react-router-dom.
- Git/GitHub, branches `feat/ucXXX-nome`.

Comandos úteis:
- Backend (em `backend/`): `python manage.py check`, `python manage.py test turmas`, `python manage.py runserver`
- Frontend (em `frontend/`): `npm run dev`, `npm run build`

## Convenções que devem ser mantidas

- Regras de negócio no backend (serializers e `services.py`). O frontend só valida para dar rapidez.
- HTTP: 409 para duplicidade e concorrência, 422 para regra de negócio, 403 para permissão, 400 para validação de campo.
- Concorrência otimista: o PUT envia `ts_modificacao`; se for diferente do banco, 409.
- Exclusão lógica (`ind_ativo`), nunca DELETE físico.
- Mensagens exatamente como estão nos UCs.
- E-mails sempre pela fila (`enfileirar_email`); em desenvolvimento usa o backend de console.
- Notas e médias com `Decimal` (nunca float).
- Tabelas com `db_table = 'tb_...'`, seguindo os UCs.

## Decisões de escopo já tomadas

1. Código de acesso da turma: 8 caracteres com travessão (XXXX-XXXX).
2. Quem gerencia turmas e matrículas: PROFESSOR_DISCIPLINA. COORDENADOR_CURSO e ORIENTADOR só consultam. (Hoje o backend mostra ao professor só as turmas em que ele é o responsável.)
3. Match do UC_005: ranking por compatibilidade (tags, linhas, palavras-chave do Lattes) e, no empate, menor carga. Usado no seletor do UC_004 **e** (desde 20/11/2026, a pedido) no painel `/match`. O painel só recomenda; nunca vincula.
4. Lattes obrigatório para todo docente e todo membro de banca, gravado como `https://lattes.cnpq.br/ID16`. Entrada manual **ou** importação do XML que o próprio docente exporta da Plataforma Lattes (sem acesso externo). Docente sem Lattes não pode ser orientador nem membro de banca.
5. O orientador é gravado só em `tb_vinculo_orientacao`. A troca de orientador é do Professor da Disciplina (UC_004, FA02).
6. Limite ideal de 10 orientandos: com 10 mostra alerta, mas nunca bloqueia.
7. `dt_limite_notas` fica na Turma.
8. Mural (UC_011): "aprovado com ressalvas" aparece.

## Estado atual do código

### Backend (apps)
- `core`: ModeloBase, Curso, Auditoria, FilaEmail, permissions (`tem_perfil`, `PERFIS_DOCENTES`), `ErroDeRegra`, fila de e-mails, `auditoria.registrar()`.
- `usuarios`: Usuario (e-mail = username), perfis como Grupos (ALUNO, ORIENTADOR, PROFESSOR_DISCIPLINA, COORDENADOR_CURSO), login JWT, `auth/me`, busca de alunos.
- `turmas` (UC_001 e UC_002): Turma, Matricula, auto-inscrição, inclusão direta, remoção com justificativa e e-mail, `matriculas/minhas`.
- `tccs` (UC_003 + UC_004): TrabalhoTcc (`tb_trabalho_tcc`, sem coluna de orientador), VinculoOrientacao (`tb_vinculo_orientacao`), regras em `tccs/services.py` (`vincular`, `substituir_orientador`, `carga_orientador`, `calcular_afinidade`, `tcc_tem_movimentacao`).
- `usuarios` também tem PerfilDocente (`tb_perfil_docente`) e DocenteAreaInteresse (`tb_docente_area_interesse`) do UC_005.
- `core` também tem ParametroSistema (`tb_parametro_sistema`, `obter_parametro_int`); LIMITE_IDEAL_ORIENTANDOS = 10 criado por migração. FilaEmail aceita `anexo_ics`, `dt_agendamento` (envio futuro) e `chave_referencia` (`cancelar_pendentes`).
- E-mail em desenvolvimento: `MAILERS` (Django 6.1) com backend de console. **Não** usar `EMAIL_BACKEND`/`EMAIL_*` (o Django 6.1 dá erro se coexistirem).
- `atas` (UC_006): AtaReuniao (`tb_ata_reuniao`), `atas/services.py` (registrar, validar, devolver, `assiduidade_da_turma`, semáforo 15/30 dias).
- `avaliacao` (UC_007): InstrumentoAvaliacao + CriterioRubrica; `avaliacao/services.py` tem `calcular_nota()`, `nota_individual()` e `media_final()` (UC_009 RN01, Decimal, notas normalizadas para 0-10), `instrumento_vigente()`, versionamento (RN02) e `instrumento_em_uso()` (consulta `tb_nota_criterio_membro` e `vl_nota_individual`).
- `bancas` (UC_009): NotaCriterioMembro, DocumentoEmitido (código de verificação + SHA-256), TransicaoTcc1Tcc2; `bancas/defesa.py` (planilha, auto-save, submissão, consolidação, TCC2), `bancas/documentos.py` (PDF com **ReportLab**, não WeasyPrint). Status da banca: AGENDADA → EM_ANDAMENTO → CONCLUIDA (ou CANCELADA). PDFs em `backend/media/` (fora do git), baixados só por views com permissão.
- `dashboards` (UC_010): `painel.py` (3 visões por perfil) e `relatorios.py` (5 relatórios, CSV com BOM e PDF; R05 com código de verificação).
- `mural` (UC_011): MuralPublicacao; imagens validadas e regravadas com Pillow (sem EXIF); QR do DOI em SVG via ReportLab.
- `bancas` (UC_008): BancaDefesa, MembroBanca (token individual p/ UC_009), AvaliadorExterno; `bancas/services.py` (prazos TCC1/TCC2, conflito de horário, .ics RFC 5545, link Google Agenda, lembrete 24h pela fila).
- `usuarios/lattes.py`: leitura do XML do Lattes (defusedxml), prévia e mesclagem sem perder dados. `tccs/match.py`: pontuação e painel do Match.
- `dashboards` (UC_004 A1.4): `alertas-sobrecarga` — parte de `ind_alerta_sobrecarga` e confirma com `carga_orientador()` atual.
- `bancas/google_calendar.py`: OAuth 2.0 + Calendar API (urllib); tokens cifrados com `core/cripto.py` (Fernet); sincroniza depois do commit; banca CANCELADA remove eventos (`bancas/signals.py`).
- Turma tem `dt_inicio_letivo`/`dt_fim_letivo` (opcionais; quando preenchidos limitam as atas, UC_006 RN01).
- Dependências novas: `cryptography`, `defusedxml`, `reportlab` (+ `pillow`) (no `requirements.txt`, que está em UTF-16).

### Rotas novas (UC_009 a UC_011)
- UC_009: `GET /api/v1/planilha/{token}/`, `PUT .../rascunho/`, `POST .../submeter/` (link seguro, sem login); `GET /api/v1/bancas/{id}/minha-planilha/`, `POST .../avaliacoes-individuais/`, `POST .../consolidar/`, `GET .../ata/`, `GET .../declaracao/`, `POST .../encaminhar-tcc2/`; público: `GET/POST /api/v1/documentos/verificar/{codigo}/`
- UC_010: `GET /api/v1/dashboards/resumo/?visao=&ano=&periodo=`, `GET /api/v1/relatorios/dados/` e `/exportar/?tipo=1..5&formato=pdf|csv`
- UC_011: público `GET /api/v1/mural/trabalhos-tcc2/` e imagens/QR; aluno `GET/POST /api/v1/mural/minha-publicacao/`; professor `/api/v1/mural/moderacao/`
- Frontend público: `/planilha/:token`, `/verificar/:codigo`, `/mural-tcc`; logado: `/dashboard`, `/mural/publicar`, `/mural/moderacao`, `/integracoes`, `/match`

### Rotas de turmas (`backend/turmas/urls.py`)
- `GET/POST /api/v1/turmas/` (listar com filtros `ano_letivo`, `periodo_letivo`, `id_curso`, `ind_nivel_tcc` / criar → `{mensagem: M01, turma}`)
- `GET/PUT /api/v1/turmas/{id}/` (PUT exige `ts_modificacao` → `{mensagem: M02, turma}`)
- `POST /api/v1/turmas/{id}/inativar/` (M04; M07 se houver ata VALIDADA ou banca AGENDADA/EM_ANDAMENTO/CONCLUIDA)
- `GET /api/v1/turmas/{id}/assiduidade/` (UC_006 FA02)
- Erros de regra: `{detail, campo?}` (`ErroDeRegra(..., campo='cod_turma')`)

### Rotas de TCC e docentes
- `GET/POST /api/v1/tccs/` (lista por perfil; `?id_turma=`, `?papel=orientando` / cria → `{mensagem: M01, alerta_sobrecarga, tcc}`)
- `GET /api/v1/tccs/meu/` (aluno: `{matricula, tcc}`)
- `GET/PUT /api/v1/tccs/{id}/` (PUT só o aluno autor; não muda orientador; aceita `id_coorientador`)
- `POST /api/v1/tccs/{id}/cancelar/`, `POST .../vinculo-orientacao/`, `POST .../substituir-orientador/` (FA02)
- `GET /api/v1/docentes/orientadores-ativos/?area=&id_turma=`, `GET/PUT /api/v1/docentes/perfil/`
- UC_006: `GET/POST /api/v1/tccs/{id}/atas/`, `GET/PUT /api/v1/atas/{id}/`, `PATCH /api/v1/atas/{id}/validar/`, `PATCH /api/v1/atas/{id}/devolver/`
- UC_007: `GET/POST /api/v1/instrumentos/`, `GET/PUT /api/v1/instrumentos/{id}/`, `POST .../inativar/`
- UC_008: `GET/POST /api/v1/bancas/`, `GET/PUT /api/v1/bancas/{id}/` (reagendar), `GET /api/v1/bancas/trabalhos-disponiveis/`, `GET/POST /api/v1/bancas/avaliadores-externos/`
- `GET/POST /api/v1/turmas/{id}/matriculas/`
- `POST /api/v1/turmas/{id}/matriculas/{id_aluno}/remover/`
- `POST /api/v1/turmas/entrar/`
- Também: `POST /api/v1/matriculas/auto-inscricao/`, `GET /api/v1/matriculas/minhas/`, `GET /api/v1/usuarios/alunos/`

### Frontend (`frontend/src/`)
- `api/client.ts` (axios com JWT), `api/matriculas.ts`, `api/turmas.ts` (exporta `Pagina<T>`), `api/tccs.ts` (`tccsApi`, `docentesApi`), `api/atas.ts`, `api/instrumentos.ts`, `api/bancas.ts`
- `auth/AuthContext.tsx` (`useAuth()` com `usuario`, `temPerfil`, `logout`), `auth/RotaProtegida.tsx` (aceita `perfis`)
- `types/`: `auth`, `matricula`, `turma`, `tcc`, `ata`, `instrumento`, `banca`; `messages.ts` (`MSG.turma`, `tcc`, `vinculo`, `perfil`, `ata`, `instrumento`, `banca`, `matricula`)
- Páginas: `Login`, `Cadastro`, `Inicio` (por perfil), `matriculas/*`, `turmas/*`, `tccs/*`, `docentes/PerfilDocentePage`, `atas/AtasTcc` (embutido em Meu TCC e na ficha do TCC) + `AtaFormModal` + `AssiduidadePage`, `instrumentos/*`, `bancas/BancasPage` + `AgendarBancaModal` + `ExaminadorExternoModal`
- Rotas: `/meu-tcc` (ALUNO), `/tccs/:id` e `/bancas` (todos), `/turmas/:id/tccs`, `/turmas/:id/assiduidade`, `/instrumentos` (PROF. DISCIPLINA), `/orientandos` e `/perfil-docente` (docentes)
- **Não existem** (apesar de o guia citar): `api/erros.ts`, `types/comum.ts`.

## Diferenças conhecidas entre o guia e o código real

- Remoção de matrícula: o código usa `POST .../remover/`; o guia usa DELETE.
- Inativação de turma: o código usa `POST .../inativar/`; o guia usa DELETE.
- A interface `Pagina<T>` está declarada dentro de `api/matriculas.ts`, e não em `types/comum.ts`.
- Os acentos aparecem quebrados (`cÃ³digo`) quando um arquivo é lido pelo `Get-Content` do PowerShell. Isso é só exibição; no VS Code os arquivos estão corretos.

## Concluído (branch `feat/uc002-matriculas`)

- UC_001 (`fed43e2`), UC_002 (`30a95a8`), UC_003 + UC_004 + perfil docente do UC_005 (`ca37cf9`).
- UC_005 a UC_011 prontos, **sem commit** (o usuário faz os commits). 219 testes.
- O banco de testes exige que o usuário do PostgreSQL tenha `CREATEDB`.
- Rodar testes: `.\venv\Scripts\python.exe manage.py test turmas tccs usuarios atas avaliacao bancas dashboards mural` (em `backend/`).
- Lembretes de banca só saem se a fila rodar continuamente: `.\venv\Scripts\python.exe manage.py enviar_fila --loop`.

## Pendências conhecidas

- UC_008 Google Calendar: OAuth real feito em 20/11/2026 (usuário 6) e leitura real da Calendar API OK (HTTP 200). **Falta o teste real de criar/atualizar/remover evento**, que acontece ao agendar/reagendar/cancelar uma banca.
- UC_006 RN01: turmas antigas sem `dt_inicio_letivo`/`dt_fim_letivo` só têm a regra da data futura; preencher as datas em Gestão de Turmas.
- UC_010: a Turma não tem capacidade de vagas; "saldo de vagas" = capacidade docente (aptos × limite) − orientandos.
- UC_011 RNF: o cache offline do mural usa localStorage (não Service Worker); imagens dependem do cache HTTP do navegador.

## Roteiro geral

Todos os UCs (001 a 011) implementados. Próximo: teste manual completo com o time e revisão da documentação em `docs/`.

Prazos: o TP3 estava marcado para 18/11/2026 e o TP4 para 09/12/2026 (confirmar com o time se mudaram).
