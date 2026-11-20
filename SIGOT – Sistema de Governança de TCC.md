Sistema web para gerenciar o Trabalho de Conclusão de Curso (TCC1 e TCC2) da Escola Superior de Tecnologia da Universidade do Estado do Amazonas (UEA/EST). O sistema cobre turmas e matrículas, propostas de TCC, vínculo de orientação, atas de orientação, bancas examinadoras, avaliação e emissão de documentos.

Projeto da disciplina de Engenharia de Software.

Equipe
Davi Pinheiro
Diego Belarmino
Ícaro Benarrós
Iohana Melo

Cliente: Diana Maria da Camara Gorayeb

Tecnologias
Camada	Tecnologias
Backend	Python 3.12, Django, Django REST Framework, PostgreSQL, JWT (simplejwt), drf-spectacular, django-filter, WeasyPrint
Frontend	React, TypeScript, Vite, React Bootstrap, Axios, React Router
Versionamento	Git e GitHub
Estrutura do repositório
sigot/
├── backend/          # API REST em Django
│   ├── core/         # base comum: auditoria, fila de e-mails, permissões, erros
│   ├── usuarios/     # usuários, perfis e autenticação JWT
│   ├── turmas/       # turmas e matrículas (UC_001 e UC_002)
│   └── tccs/         # propostas de TCC e vínculo de orientação (UC_003)
├── frontend/         # aplicação React + TypeScript
│   └── src/
│       ├── api/      # chamadas à API (axios)
│       ├── auth/     # contexto de login e rotas protegidas
│       ├── pages/    # telas
│       ├── routes/   # rotas da aplicação
│       └── types/    # interfaces TypeScript
├── docs/             # casos de uso, requisitos e cronograma
├── CLAUDE.md         # contexto do projeto para o assistente de IA
└── README.md
Perfis de acesso

Os perfis são grupos do Django:

Perfil	O que faz
ALUNO	Entra em turmas pelo código de acesso, cadastra o TCC e registra atas
ORIENTADOR	Acompanha orientandos e valida atas
PROFESSOR_DISCIPLINA	Gerencia turmas, matrículas, orientadores e bancas
COORDENADOR_CURSO	Consulta turmas, alunos, TCCs e indicadores

Alunos se cadastram pela própria tela de cadastro. Docentes são criados pelo painel /admin/ do Django.

Como rodar o projeto (Windows / PowerShell)
Pré-requisitos
Python 3.12
Node.js (versão LTS)
PostgreSQL
Git
1. Clonar o repositório
powershell
git clone <URL_DO_REPOSITORIO>
cd sigot
2. Backend
powershell
cd backend

# Criar e ativar o ambiente virtual
python -m venv venv
.\venv\Scripts\Activate.ps1

# Instalar as dependências
pip install -r requirements.txt

# Criar as tabelas no banco
python manage.py migrate

# Carregar os dados iniciais (cursos e perfis)
python manage.py seed

# Criar o usuário administrador (use o e-mail como nome de usuário)
python manage.py createsuperuser

# Iniciar o servidor
python manage.py runserver

A API fica disponível em http://localhost:8000/api/v1/ e o painel administrativo em http://localhost:8000/admin/.

Antes do migrate, crie o banco no PostgreSQL e confira os dados de conexão nas configurações do backend.

3. Frontend

Em outro terminal:

powershell
cd frontend
npm install
npm run dev

A aplicação abre no endereço mostrado pelo Vite (normalmente http://localhost:5173).

4. Envio de e-mails

Os e-mails do sistema entram em uma fila. Para processá-la:

powershell
cd backend
python manage.py enviar_fila

Em desenvolvimento, os e-mails aparecem no próprio terminal, sem envio real.

Testes
powershell
# Backend (todos os testes)
cd backend
python manage.py test

# Backend (um app específico)
python manage.py test turmas

# Frontend (verifica erros de compilação)
cd frontend
npm run build
Casos de uso
Caso de uso	Descrição	Situação
UC_001	Manter Turmas de TCC	Backend pronto; tela do professor em andamento
UC_002	Gerenciar Matrículas e Auto-inscrição	Backend e telas prontos; ajustes em andamento
UC_003	Manter Proposta de TCC	Backend implementado
UC_004	Vincular Orientador e Validar Carga Docente	A fazer
UC_005	Realizar Match Aluno-Orientador	A fazer (parte do UC_004)
UC_006	Gerenciar Atas de Orientação e Assiduidade	A fazer
UC_007	Manter Critérios de Avaliação	A fazer
UC_008	Agendar Banca Examinadora	A fazer
UC_009	Avaliar Defesa e Emitir Documentação	A fazer
UC_010	Consultar Dashboards e Exportar Relatórios	A fazer
UC_011	Exibir Mural Digital de TCC2	A fazer

As especificações completas estão na pasta docs/.

Convenções do projeto
Regras de negócio no backend (serializers e services.py). O frontend só valida para dar resposta mais rápida ao usuário.
Códigos HTTP: 400 para erro de campo, 403 para falta de permissão, 409 para duplicidade ou conflito de edição, 422 para regra de negócio.
Concorrência otimista: toda edição envia ts_modificacao; se o registro mudou no banco, a API devolve 409.
Exclusão lógica: registros são inativados (ind_ativo), nunca apagados.
Mensagens exatamente como estão nos casos de uso.
E-mails sempre pela fila (enfileirar_email).
Notas e médias com Decimal, nunca float.
Tabelas nomeadas conforme os casos de uso (tb_...).
Fluxo de trabalho no Git
Uma branch por caso de uso: feat/ucXXX-nome (exemplo: feat/uc004-orientador).
Mensagens de commit no padrão tipo(escopo): descrição. Exemplos:
feat(turmas): tela de gestão de turmas do professor
fix(matriculas): corrige campo da justificativa de remoção
Cada caso de uso termina com testes automatizados, teste manual e commit.
