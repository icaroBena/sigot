# SIGOT — Design System

> Sistema Integrado de Gestão de Orientação e Trabalhos de Conclusão de Curso
> Universidade do Estado do Amazonas · Escola Superior de Tecnologia

Este documento é a **referência visual permanente** do frontend do SIGOT. Toda tarefa que crie ou modifique página, componente, formulário, tabela, modal, navegação ou responsividade deve consultá-lo e respeitá-lo. Quando uma situação não estiver prevista aqui, a decisão deve seguir os princípios da seção 2 e, depois, ser registrada neste arquivo.

Versão 1.1 · 23/11/2026 — paleta alinhada à logo da UEA, análise das capturas reais das referências, fotografias da fauna amazônica no login.

### Recursos visuais no projeto

| Arquivo | Conteúdo | Uso |
|---|---|---|
| `frontend/src/assets/marca/uea-logo.png` | Logo circular da UEA (512 × 512, fundo transparente) | Cabeçalho do portal, login, PublicLayout |
| `frontend/src/assets/marca/uea-faixa.webp` | Banner institucional da UEA (logo + grafismo de triângulos sobre floresta) | Referência do grafismo; uso opcional no cabeçalho do Mural (seção 8.9) |
| `frontend/src/assets/login/onca-pintada.webp` | Onça-pintada (*Panthera onca*) | Fotografia do login |
| `frontend/src/assets/login/macaco-de-cheiro.webp` | Macaco-de-cheiro (*Saimiri* sp.) | Fotografia do login |
| `frontend/src/assets/login/papagaio.webp` | Papagaio-do-mangue (*Amazona amazonica*) | Fotografia do login |

> As capturas de tela das referências (portal UEA e SGI) **não** foram salvas no repositório: a do SGI mostra um CPF no campo de login e a do portal mostra nome e matrícula de um aluno.

---

## Sumário

1. [Diagnóstico do frontend atual](#1-diagnóstico-do-frontend-atual)
2. [Direção estética e princípios](#2-direção-estética-e-princípios)
3. [Análise das referências](#3-análise-das-referências)
4. [Identidade visual](#4-identidade-visual)
5. [Paleta de cores](#5-paleta-de-cores)
6. [Tipografia](#6-tipografia)
7. [Espaçamento, grade e estrutura](#7-espaçamento-grade-e-estrutura)
8. [Estrutura do portal](#8-estrutura-do-portal)
9. [Navegação](#9-navegação)
10. [Página inicial por perfil](#10-página-inicial-por-perfil)
11. [Tela de login e páginas institucionais](#11-tela-de-login-e-páginas-institucionais)
12. [Componentes](#12-componentes)
13. [Ícones](#13-ícones)
14. [Adaptação aos perfis](#14-adaptação-aos-perfis)
15. [Responsividade](#15-responsividade)
16. [Acessibilidade](#16-acessibilidade)
17. [Microinterações](#17-microinterações)
18. [Implementação com React Bootstrap](#18-implementação-com-react-bootstrap)
19. [Exemplos práticos](#19-exemplos-práticos)
20. [Restrições e checklist](#20-restrições-e-checklist)
21. [Plano de adoção](#21-plano-de-adoção)

---

## 1. Diagnóstico do frontend atual

Levantamento feito em 23/11/2026 sobre `frontend/src/`.

### Stack

| Item | Situação |
|---|---|
| Framework | React 19 + TypeScript + Vite |
| UI | `react-bootstrap` 2.10 + `bootstrap` 5.3 (CSS compilado, sem Sass) |
| Rotas | `react-router-dom` 7 (`routes/AppRoutes.tsx`) |
| Ícones | **Nenhuma biblioteca instalada** |
| Fontes | Nenhuma; usa a pilha padrão do Bootstrap |
| CSS próprio | `index.css` e `App.css` são **restos do template do Vite** (roxo `#aa3bff`, `#root` com 1126px e borda) e **não são importados** em lugar nenhum. Apenas `bootstrap.min.css` é carregado em `main.tsx` |
| `index.html` | `lang="en"` e `<title>frontend</title>` |

### Padrões encontrados

| Ponto | O que existe hoje | Problema |
|---|---|---|
| Layout comum | Não há. Cada página cria seu `<Container>` | Sem cabeçalho, menu, identificação do usuário ou rodapé. Não há como saber em que área do sistema se está |
| Navegação | Botões **"Voltar"** em 12 páginas (`navigate('/')` ou `navigate(-1)`) e 10 cards no Início | A navegação depende de voltar à página inicial |
| Margens | `mt-4 mb-5`, `mt-5`, `mt-4`, `py-3`, `py-4`, `my-5` | Distância do topo varia entre telas |
| Larguras | `420px`, `560px`, `44rem`, `48rem`, `56rem` e `Container` fluido | Sem regra para formulário, leitura ou listagem |
| Título de página | `<h3>` na maioria; `<h2>` e `<h4>` em algumas | Hierarquia inconsistente |
| Uso de `Card` | 119 ocorrências; filtros, tabelas e atalhos dentro de cards | Excesso de cards e cards sem função |
| Estilos inline | 51 `style={{...}}`, sobretudo `maxWidth` | Valores mágicos espalhados |
| Cores de status | Banca: Agendada = `primary`, Em andamento = `info`. Match: Alta = `success`, Média = `primary`, Baixa = `info`. Ata pendente = `secondary` | A mesma cor significa coisas diferentes em telas diferentes |
| Botão de criação | "Nova Turma" usa `variant="success"`; outras telas usam `primary` | A ação principal não tem cor fixa |
| Mural (UC_011) | Tema escuro próprio, com hex fixos (`#06140e`, `#0b1f17`, `#b9f3da`) | Já é verde e compatível, mas fora de qualquer token |
| Feedback | `Alert` para tudo (87 ocorrências), `Spinner` + texto para carregamento, `Alert info` para listas vazias | Estado vazio parece aviso; sucesso não some sozinho |

### Dados disponíveis do usuário autenticado

`GET /auth/me/` (`types/auth.ts`): `id`, `email`, `first_name`, `last_name`, `matricula`, `curso_origem` (pode ser `null`) e `perfis[]`.
**O cartão de perfil e o cabeçalho usam somente esses campos.** Foto, telefone, semestre e outros dados não existem e não devem aparecer.

### Tipos de página que o sistema tem

| Tipo | Exemplos | Layout |
|---|---|---|
| Entrada institucional | `/login`, `/cadastro` | AuthLayout (seção 11) |
| Portal (logado) | `/`, `/turmas`, `/bancas`, `/meu-tcc`, `/dashboard`... | PortalLayout (seção 8) |
| Pública com função específica | `/planilha/:token`, `/verificar/:codigo` | PublicLayout (seção 8.8) |
| Vitrine / TV | `/mural-tcc` | Tema escuro próprio (seção 8.9) |

---

## 2. Direção estética e princípios

### Conceito: **"Portal acadêmico sereno"**

O SIGOT deve parecer o **portal oficial de uma universidade que funciona bem**, e não um painel administrativo de template. A sensação desejada é a de um documento institucional bem diagramado: fundo claro, muito ar, verde profundo usado com moderação, títulos com serifa que lembram papel timbrado e componentes discretos.

A identidade regional amazônica aparece **na entrada do sistema** (login, cadastro e mural), com fotografias da fauna amazônica (onça-pintada, macaco-de-cheiro, papagaio) e o grafismo de triângulos da UEA. Dentro do portal, quem fala é a organização, com a logo da UEA no cabeçalho e o verde da universidade.

### Princípios (em ordem de prioridade)

1. **Clareza antes de decoração.** Cada elemento visual precisa ter uma função: identificar, agrupar, orientar ou dar feedback.
2. **Uma ação principal por região.** Cada página tem no máximo um botão primário visível por área (cabeçalho da página, rodapé do modal, barra do formulário).
3. **Estrutura por tipografia e espaço, não por caixas.** Seções se separam por título, espaço e um divisor fino. Card só quando o conteúdo é uma unidade independente (seção 12.5).
4. **A cor significa algo.** Verde é ação e identidade. As cores semânticas aparecem só em feedback e status. Nenhuma tela usa cor "porque fica bonito".
5. **Consistência acima de criatividade local.** Situações equivalentes usam o mesmo componente, no mesmo lugar e com o mesmo texto.
6. **O perfil muda o conteúdo, nunca o visual.** O aluno e o coordenador veem o mesmo SIGOT, com atalhos diferentes.
7. **Acessível por padrão.** Contraste AA, foco visível e teclado em tudo (seção 16).

### O SIGOT **não** é

- Um dashboard escuro com gráficos coloridos na página inicial.
- Um mosaico de cards com sombra, todos do mesmo tamanho.
- Uma interface com gradientes, vidro fosco, neon ou ilustrações 3D.
- Um sistema com emoji como ícone, badge em todo lugar ou "Bem-vindo! 🎉".

---

## 3. Análise das referências

Análise feita sobre as capturas de tela enviadas pelo time em 23/11/2026. As cores citadas foram medidas nos pixels das imagens.

### 3.1 Referência 1 — Portal acadêmico da UEA ("Aluno On-line")

**O que a captura mostra:**

- **Cabeçalho branco**, só com a logo da UEA à esquerda e "Olá, {nome}" + avatar circular com a inicial (verde `#007F5F`) à direita. Sem menu horizontal.
- **Fundo da página** `#F7F9FA`, quase branco.
- **Cartão do usuário em verde-escuro** (`#2D4C44`), com avatar, nome, matrícula, curso e unidade em branco. Ao fundo, desenhos de linha (ícones acadêmicos) em baixa opacidade. É o único bloco escuro da página e funciona como âncora visual.
- **Atalhos rápidos** em grade de 5 × 2: blocos quase quadrados, brancos, com um **ícone branco dentro de um quadrado verde** (`#007F5F`) e o nome abaixo. Sem descrição.
- **Agenda** na coluna direita: faixa da semana com o dia atual em quadrado verde preenchido, navegação ‹ Hoje › e lista por dia.
- **Rodapé verde-escuro** (`#1A5144`) com o copyright em branco.
- Botão principal ("Ir para aluno on-line") em verde-escuro, com seta.

**O que funciona:** o usuário sabe quem é (cartão), o que pode fazer (atalhos) e o que vem a seguir (agenda) sem rolar a tela. O verde fica concentrado em poucos pontos (cartão, ícones, dia atual, rodapé), e o resto é claro.

**O que não funciona tão bem e o SIGOT corrige:**

| Ponto fraco | No SIGOT |
|---|---|
| A agenda repete "Nenhum evento encontrado" para cada dia da semana | Lista só os dias com evento; semana vazia = uma linha (8.6) |
| Grande área vazia entre o cartão e os atalhos | Grade sem buracos; conteúdo do perfil logo abaixo dos atalhos (10.1) |
| Sem menu: para sair do Início, só pelos atalhos | Menu horizontal por perfil (9) |
| Rótulos de atalho em cinza-claro, com pouco contraste | Rótulos em `cinza-950`, peso 600 (12.6) |
| Ilustração genérica de pessoas ("Aluno On-line") | Sem ilustrações; a imagem fica restrita ao login |

**Princípios adotados no SIGOT:**

| Princípio da referência | Aplicação no SIGOT |
|---|---|
| Cabeçalho branco com logo e "Olá, nome" + avatar | Cabeçalho branco: logo UEA + SIGOT à esquerda, usuário à direita (8.3) |
| Cartão do usuário verde-escuro com grafismo | Cartão do usuário em `verde-900` com o grafismo de triângulos da UEA em baixa opacidade (10.2) |
| Atalhos com ícone em quadrado verde | Atalho com ícone branco em quadrado `verde-600` + nome (12.6) |
| Agenda na lateral | Painel "Agenda" com bancas e prazos reais da API (10.3) |
| Fundo quase branco | Fundo `cinza-50` `#F5F7F6` |
| Rodapé verde-escuro | Rodapé em `verde-900` (8.7) |
| Dia atual em quadrado verde | Mesmo padrão para "hoje" na agenda e para a página atual na paginação |

### 3.2 Referência 2 — Login do SGI da Defensoria Pública do Amazonas

**O que a captura mostra:**

- **Divisão ≈ 2/3 foto + 1/3 formulário.** Foto de rio amazônico com barco regional, ocupando toda a altura, **sem véu escuro** (a foto aparece com as cores naturais).
- Sobre a foto: logo da instituição no canto superior esquerdo; **etiqueta de local** ("São Sebastião do Uatumã/AM") no canto superior direito; nome do sistema no canto inferior esquerdo; **etiqueta de crédito** ("Foto: …") no canto inferior direito. As etiquetas são pílulas com borda branca fina e fundo translúcido escuro.
- Área do formulário **branca**, com um **padrão de escamas** cinza-claro no topo e na base, que se dissolve até o branco no centro.
- Bloco centralizado: logo do sistema → "Acesse sua conta" → subtítulo ("Informe seu CPF e senha institucional") → campos com rótulo pequeno em maiúsculas, **ícone dentro do campo** (pessoa, cadeado) e olho para mostrar a senha → link "Esqueci minha senha" em verde → botão verde "Entrar" (não ocupa a largura toda).
- Copyright pequeno no pé da coluna.

**O que funciona:** a foto diz *onde* se está antes de o sistema pedir *quem* é o usuário. As etiquetas dão contexto (lugar, autoria) sem poluir. O formulário é curto e o padrão de escamas dá textura regional sem disputar atenção.

**Princípios adotados no SIGOT:**

| Princípio da referência | Aplicação no SIGOT |
|---|---|
| Composição dividida, foto dominante | 7/5 colunas: foto da fauna amazônica + formulário (11.1) |
| Foto com cores naturais | Sem véu geral; apenas um degradê na base para o texto (11.3) |
| Logo institucional sobre a foto | Logo da UEA + "Escola Superior de Tecnologia" no canto superior esquerdo |
| Etiqueta de local | **Etiqueta da espécie** ("Onça-pintada · *Panthera onca*") no canto superior direito |
| Etiqueta de crédito | Etiqueta "Foto: …" no canto inferior direito, quando a autoria for conhecida |
| Nome do sistema no pé da foto | "SIGOT · Sistema Integrado de Gestão de Orientação e TCC" no canto inferior esquerdo |
| Padrão de escamas no formulário | **Grafismo de triângulos da UEA** em `verde-50`/`verde-100`, no topo e na base da coluna (11.4) |
| Ícones dentro dos campos e olho na senha | Mantido: ícone `envelope`/`lock` à esquerda e `eye` à direita (11.2) |
| Botão verde destacado | Botão primário `lg`, largura total (melhor alvo de toque) |

**O que não foi adotado:** logo, textos, fotos, padrão de escamas e cores da Defensoria; rótulos em maiúsculas (dificultam a leitura); campos com fundo azulado (o SIGOT usa fundo branco). A composição dividida e a fotografia ficam **restritas às telas de entrada**.

### 3.3 Síntese

```
               UEA (organização)                 SGI (apresentação)
                      │                                  │
   estrutura do portal, perfil,          composição dividida, fotografia,
   atalhos, painéis, rodapé              hierarquia, acabamento, formulário
                      │                                  │
                      └──────────────┬───────────────────┘
                                     ▼
                     SIGOT · "Portal acadêmico sereno"
          entrada com identidade regional  →  portal com clareza institucional
```

A ponte entre as duas referências é a **marca da UEA**: o verde da logo vira a cor primária, e o grafismo de triângulos do banner da universidade aparece no login (no lugar das escamas do SGI) e no cartão do usuário do portal (no lugar dos desenhos de linha). Assim, quem entra pela tela de login reconhece o portal como continuação dela.

---

## 4. Identidade visual

### 4.1 Assinatura do portal: UEA + SIGOT

O SIGOT é um sistema **da** UEA, então a assinatura combina a logo da universidade com o nome do sistema:

```
 ╭───╮ │ SIGOT
 │UEA│ │ Gestão de TCC · Escola Superior de Tecnologia
 ╰───╯ │
 logo   divisor 1px cinza-200   logotipo tipográfico
```

- **Logo da UEA** (`assets/marca/uea-logo.png`): 40px no cabeçalho, 56px no login, 32px no celular.
- **Divisor** vertical de 1px `cinza-200`, com 12px de espaço de cada lado.
- **Logotipo SIGOT** em serifa (seção 6), 1.25rem, peso 600, `verde-800`, espaçamento entre letras de 0.02em.
- **Descritor** (só a partir de 992px): "Gestão de TCC · Escola Superior de Tecnologia" em sans 0.75rem, `cinza-700`.
- **Em fundo escuro** (rodapé, mural): a logo circular funciona sem alteração (ela tem fundo verde próprio); o logotipo SIGOT fica branco e o descritor em `verde-claro-escuro`.
- **Favicon:** a logo da UEA reduzida para 32 × 32 e 180 × 180 (Apple), no lugar do `favicon.svg` do Vite.

### 4.2 Regras de uso da logo da UEA

A logo foi fornecida pelo time para uso no SIGOT, que é um sistema acadêmico da própria universidade. Mesmo assim, ela pertence à UEA e deve ser tratada como marca:

- **Não** distorcer, recolorir, girar, recortar, aplicar sombra, contorno ou transparência.
- **Não** colocar sobre fotografia sem área de respiro: sobre a foto do login, a logo fica no canto, onde a imagem é mais escura e uniforme.
- **Área de proteção:** espaço livre em volta igual a 1/4 do diâmetro da logo.
- **Tamanho mínimo:** 32px de diâmetro (abaixo disso, o texto "UNIVERSIDADE DO ESTADO DO AMAZONAS" fica ilegível).
- **Texto alternativo:** `alt="Universidade do Estado do Amazonas"`. Quando estiver dentro do link para o Início: `aria-label="SIGOT — Início"` no link e `alt=""` na imagem, para não ler duas vezes.
- O **grafismo de triângulos** do banner (`uea-faixa.webp`) pode ser redesenhado como padrão geométrico em SVG (seção 11.4) para uso decorativo discreto. O banner inteiro, com a foto de floresta, não é usado como fundo de páginas internas.
- Se a universidade publicar um manual de marca, ele prevalece sobre esta seção.

### 4.3 Personalidade

| Somos | Não somos |
|---|---|
| Institucional | Burocrático ou antiquado |
| Sereno | Frio ou sem vida |
| Preciso | Técnico demais |
| Regional na entrada | Folclórico ou decorado |
| Contemporâneo | Moda passageira |

### 4.4 Tom dos textos de interface

- Os textos das regras de negócio seguem **exatamente** os UCs (mensagens M01, M02...). O design system não altera mensagens.
- Rótulos de botão começam com verbo no infinitivo: "Salvar", "Agendar banca", "Inativar turma".
- Títulos de página são substantivos: "Turmas", "Bancas examinadoras", "Meu TCC".
- Use maiúscula só na primeira palavra e em nomes próprios ("Bancas examinadoras", e não "Bancas Examinadoras"). Siglas como TCC, UEA e Lattes mantêm a grafia.
- Sem exclamação, emoji ou informalidade ("Olá, Maria" é aceitável; "Oi, Maria! 👋" não é).

---

## 5. Paleta de cores

### 5.1 Justificativa

- **O verde da logo da UEA como cor principal.** A logo vai de `#006931` (verde-escuro) a `#038E33`, com `#00A400` no banner. O tom mais escuro, `#006931`, vira a cor primária do SIGOT: é a cor da própria universidade e tem contraste de 6.9:1 com o branco, então serve para botão, link e texto. Os tons mais claros da logo (`#038E33`, `#00A400`) têm contraste baixo (4.3:1 e 3.3:1) e por isso ficam **só** em elementos gráficos e decorativos.
- **Escala construída a partir da logo.** Os tons escuros (hover, pressionado, rodapé) e claros (seleção, hover suave) mantêm o mesmo matiz da logo, para a interface inteira parecer da mesma família. O portal Aluno On-line usa um verde mais azulado (`#007F5F`, `#1A5144`); o SIGOT segue a **logo**, que é a marca, e não o portal, que é outro sistema.
- **Ocre como acento secundário.** A cor das águas barrentas e da terra amazônica, que também aparece na plumagem do papagaio e na pelagem da onça das fotos do login. Cria calor e contraste de matiz com o verde. Fica restrito a detalhes (filete do login, marcador de destaque, uma série de gráfico).
- **Neutros levemente esverdeados.** Os cinzas têm um leve tom verde (`#F5F7F6`, e não `#F5F5F5`), o que deixa a interface coesa sem pintar nada de verde. O fundo fica próximo do `#F7F9FA` do portal da UEA.
- **Semânticas sóbrias.** Tons fechados (vermelho tijolo, âmbar queimado, azul-rio) em vez das cores saturadas padrão do Bootstrap.

Os contrastes abaixo foram calculados pela fórmula de luminância relativa da WCAG 2.2.

### 5.2 Verde UEA (primária)

| Token | Hex | Uso | Contraste c/ branco |
|---|---|---|---|
| `verde-950` | `#062414` | Fundo do Mural (TV), degradê da base da foto do login | 16.5:1 |
| `verde-900` | `#0A3520` | **Rodapé**, **cartão do usuário**, fundo de áreas escuras | 13.6:1 |
| `verde-800` | `#004A22` | Botão primário **pressionado** (`:active`); logotipo SIGOT | 10.5:1 |
| `verde-700` | `#005828` | Botão primário em **hover**; link em hover | 8.7:1 |
| **`verde-600`** | **`#006931`** | **Cor primária** (verde-escuro da logo): botão primário, link, item ativo do menu, foco, quadrado do ícone de atalho, "hoje" na agenda | **6.9:1** |
| `verde-500` | `#038E33` | Verde-médio da logo: barras de gráfico, ícones decorativos. **Não usar em texto** | 4.3:1 |
| `verde-400` | `#00A400` | Verde-vivo do banner: só no grafismo decorativo e em ilustrações. **Nunca em texto, botão ou borda de componente** | 3.3:1 |
| `verde-300` | `#8FCBA3` | Borda de item selecionado, borda de atalho em hover | (não usar em texto) |
| `verde-200` | `#C3E3CC` | Borda de painel de destaque; grafismo do login | (não usar em texto) |
| `verde-100` | `#E2F2E7` | Fundo de item **selecionado** (linha de tabela, opção, aba ativa); avatar | — |
| `verde-50` | `#F1F9F3` | Fundo em **hover** sutil (linha de tabela, item de menu, atalho) | — |
| `verde-claro-escuro` | `#BFE5CB` | Texto secundário e foco **sobre** `verde-900` (rodapé, cartão do usuário, mural) | 9.9:1 sobre `verde-900` |

Combinações conferidas: `verde-600` sobre `verde-100` = 5.9:1; `verde-800` sobre `verde-100` = 9.0:1; branco sobre `verde-900` = 13.6:1.

### 5.3 Ocre (secundária / acento)

| Token | Hex | Uso |
|---|---|---|
| `ocre-600` | `#B7791F` | Filete decorativo do login, marcador de destaque, segunda série de gráfico. **Nunca em texto** (3.6:1) |
| `ocre-700` | `#8A5A12` | Texto em ocre quando necessário (5.9:1 com branco) |
| `ocre-100` | `#F8EEDC` | Fundo de realce pontual (ex.: "prazo hoje") |

### 5.4 Neutros

| Token | Hex | Uso | Contraste c/ branco |
|---|---|---|---|
| `cinza-950` | `#1C2321` | **Texto principal**, títulos | 15.6:1 |
| `cinza-700` | `#4A5551` | **Texto secundário**: descrições, cabeçalho de tabela, metadados | 7.8:1 |
| `cinza-600` | `#636D69` | Texto auxiliar: placeholder, legenda, contador. Mínimo permitido para texto | 5.4:1 (4.9:1 sobre `cinza-50`) |
| `cinza-500` | `#8A9590` | **Borda de campo de formulário** (contraste ≥ 3:1 exigido para componentes); ícones inativos | 3.1:1 |
| `cinza-300` | `#C9D1CD` | Borda de botão secundário, borda de campo desabilitado | — |
| `cinza-200` | `#DDE3E0` | **Borda de painel e card** | — |
| `cinza-150` | `#E7ECE9` | **Divisores** (linhas de tabela, separador de seção) | — |
| `cinza-100` | `#EEF2F0` | Superfície alternativa: cabeçalho de tabela, barra de filtros, campo desabilitado | — |
| `cinza-50` | `#F5F7F6` | **Fundo da página** do portal | — |
| `branco` | `#FFFFFF` | **Superfície**: cabeçalho, painéis, cards, modais, campos | — |

### 5.5 Semânticas

Cada cor semântica tem três tons: **texto/sólido**, **fundo suave** e **borda**.

| Papel | Texto / sólido | Fundo | Borda | Uso |
|---|---|---|---|---|
| Sucesso | `#1E7A46` | `#E7F4EC` | `#A8D5B9` | Operação concluída, ata validada, banca concluída, aprovado |
| Aviso | `#7A4F00` (texto) · `#D99A00` (marcador) | `#FFF5DB` | `#F0D48A` | Alerta de sobrecarga, devolvida para ajuste, aprovado com ressalvas, prazo próximo |
| Erro | `#B42318` | `#FDECEA` | `#F1B5AE` | Erro de validação, falha de requisição, reprovado, situação crítica |
| Informação | `#1F5F7A` | `#E7F1F5` | `#A9CAD8` | Orientações, avisos neutros, "em andamento" |
| Neutro | `#4A5551` | `#EEF2F0` | `#DDE3E0` | Pendente, cancelada, inativa, rascunho |

Regras:
- **Sucesso ≠ primária.** Os dois verdes são próximos de propósito (coerência), por isso o sucesso **sempre** vem com ícone (`check-circle`) ou texto explícito. Nunca use `success` para botão de ação; use `primary`.
- O amarelo do aviso **nunca** é usado como texto sobre branco; use `#7A4F00`.
- Nenhum status se comunica só pela cor (seção 16).

### 5.6 Estados de interação

| Estado | Botão primário | Botão secundário | Link | Item de menu | Linha de tabela |
|---|---|---|---|---|---|
| Normal | fundo `verde-600`, texto branco | fundo branco, borda `cinza-300`, texto `cinza-950` | `verde-600`, sem sublinhado em menus; sublinhado em texto corrido | texto `cinza-700` | fundo branco |
| Hover | `verde-700` | fundo `cinza-50`, borda `cinza-500` | `verde-700` + sublinhado | texto `cinza-950`, fundo `verde-50` | fundo `verde-50` (só se a linha for clicável) |
| Pressionado | `verde-800` | fundo `cinza-100` | `verde-800` | — | — |
| Foco (teclado) | contorno 2px `verde-600`, afastamento 2px | idem | idem | idem | idem |
| Desabilitado | opacidade 0.5, cursor `not-allowed` | idem | `cinza-600`, sem sublinhado | — | — |
| Carregando | rótulo "Salvando…" + spinner 16px; botão desabilitado | idem | — | — | — |

### 5.7 Estados de seleção e navegação

| Situação | Tratamento |
|---|---|
| Item ativo do menu principal | Texto `verde-600`, peso 600, **barra inferior de 3px** `verde-600`; `aria-current="page"` |
| Item ativo no menu lateral (celular) | Fundo `verde-100`, texto `verde-700`, barra esquerda de 3px `verde-600` |
| Aba ativa (`Tabs`) | Mesmo padrão do menu principal (barra inferior de 3px) |
| Linha / opção selecionada | Fundo `verde-100`, borda `verde-300` quando for um item isolado |
| Checkbox e radio marcados | Preenchimento `verde-600` |
| Tag selecionável ativa (ex.: áreas de interesse) | Fundo `verde-100`, borda `verde-300`, texto `verde-800` |
| Página atual na paginação | Fundo `verde-600`, texto branco |

### 5.8 Gráficos (UC_010)

Ordem fixa das séries: `verde-600` → `#1F5F7A` (azul-rio) → `ocre-600` → `cinza-500` → `verde-300`. Para status, use as cores semânticas. Barras com raio de 2px, sem gradiente e sem sombra. Valores sempre escritos ao lado da barra (o painel já faz isso).

---

## 6. Tipografia

### 6.1 Famílias

| Papel | Família | Por quê |
|---|---|---|
| **Títulos de página e marca** | **Source Serif 4** (600) | Serifa contemporânea, de leitura confortável, que lembra publicação acadêmica e dá o tom institucional que diferencia o SIGOT de um dashboard genérico |
| **Interface e texto** | **Source Sans 3** (400, 600, 700) | Excelente em português (acentos e cedilha bem desenhados), números legíveis e boa densidade em tabelas. É da mesma família da serifa, então as duas combinam |
| Código / identificadores | `ui-monospace, Consolas, monospace` | Código de acesso da turma (XXXX-XXXX), código de verificação de documento |

Ambas têm licença SIL OFL (livre) e **estão instaladas** como arquivos `.woff2` em `frontend/public/fonts/`, registrados em `src/styles/fontes.css` (sem dependência npm e sem requisição a serviço externo, o que também ajuda o mural offline). O tamanho base do texto é **17px** (`--bs-body-font-size: 1.0625rem`), porque a Source Sans tem letras menores que a Segoe UI. Se uma fonte não carregar, vale a pilha de fallback:

```css
--sg-font-serif: 'Source Serif 4', Georgia, 'Times New Roman', serif;
--sg-font-sans:  'Source Sans 3', 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif;
--sg-font-mono:  ui-monospace, Consolas, 'Cascadia Mono', monospace;
```

**A serifa é usada só em:** título da página (H1), logotipo SIGOT, título da tela de login/cadastro, título do Mural e número grande de indicador. Todo o resto usa sans.

### 6.2 Escala

Base de 16px. Os tamanhos usam `rem`.

| Estilo | Família | Tamanho / altura de linha | Peso | Cor | Uso |
|---|---|---|---|---|---|
| Display | Serif | 2.25rem / 1.2 (36px) | 600 | `cinza-950` ou branco | Título do login, título do Mural |
| **H1 – título da página** | Serif | 1.75rem / 1.25 (28px) | 600 | `cinza-950` | Um por página: "Turmas", "Meu TCC" |
| **H2 – seção** | Sans | 1.25rem / 1.35 (20px) | 600 | `cinza-950` | "Minhas turmas", "Membros da banca", título de modal |
| **H3 – subseção** | Sans | 1.0625rem / 1.4 (17px) | 600 | `cinza-950` | Título de painel lateral, título de card, grupo de campos |
| Rótulo de seção (overline) | Sans | 0.75rem / 1.3 | 700, maiúsculas, espaçamento 0.06em | `cinza-700` | No máximo um por bloco: "PRAZOS", "ACESSO RÁPIDO" |
| Descrição da página | Sans | 1rem / 1.5 | 400 | `cinza-700` | Frase abaixo do H1 |
| **Corpo** | Sans | 1rem / 1.5 (16px) | 400 | `cinza-950` | Texto padrão |
| Corpo pequeno | Sans | 0.875rem / 1.45 (14px) | 400 | `cinza-700` | Metadados, ajuda de campo, descrição de atalho |
| Legenda | Sans | 0.75rem / 1.4 (12px) | 400 | `cinza-600` | Rodapé, data de atualização, contador de caracteres |
| **Label de campo** | Sans | 0.875rem / 1.4 | 600 | `cinza-950` | Acima de todo campo |
| Texto de campo | Sans | 1rem | 400 | `cinza-950` | Valor digitado (16px evita zoom automático no iPhone) |
| **Cabeçalho de tabela** | Sans | 0.8125rem / 1.3 (13px) | 600 | `cinza-700` | Sem maiúsculas |
| **Célula de tabela** | Sans | 0.9375rem / 1.4 (15px) | 400 | `cinza-950` | |
| **Botão** | Sans | 0.9375rem (15px); 1rem no `lg` | 600 | conforme variante | |
| Badge de status | Sans | 0.75rem / 1 | 600 | conforme status | |
| Mensagem de feedback | Sans | 0.9375rem / 1.45 | 400 (título do alerta: 600) | cor semântica | |
| Número de indicador | Serif | 2rem / 1.1 | 600 | `cinza-950` | Totais do dashboard |

### 6.3 Regras

- **Um H1 por página.** O título da página é sempre `<h1>`, mesmo que hoje seja `<h3>`. Visualmente segue a escala acima, independentemente da tag.
- Não pule níveis (H1 → H3). Para ajustar o tamanho, use a classe, não a tag errada.
- Linhas de texto corrido com no máximo ~75 caracteres (`max-width: 68ch`) em resumos, justificativas e atas.
- Números de nota, data e quantidade usam `font-variant-numeric: tabular-nums` para alinhar em colunas.
- Nada de texto em maiúsculas além do rótulo de seção e das siglas.
- Itálico só para títulos de obras e termos estrangeiros.
- Datas no formato brasileiro: `23/11/2026`; com hora: `23/11/2026 às 14:30`; com dia da semana nos painéis: `seg., 23/11 · 14:30`.

---

## 7. Espaçamento, grade e estrutura

### 7.1 Escala de espaçamento (base 4px)

| Token | Valor | Bootstrap | Uso típico |
|---|---|---|---|
| `esp-1` | 4px | `1` | Entre ícone e texto pequeno, dentro de badges |
| `esp-2` | 8px | `2` | Entre botões, entre label e campo, entre tags |
| `esp-3` | 12px | — (`.75rem`) | Padding vertical de linha de tabela, dentro de itens de lista |
| `esp-4` | 16px | `3` | Entre campos de formulário, padding de card no celular, margem lateral no celular |
| `esp-6` | 24px | `4` | Padding de painel/card, entre blocos relacionados, margem lateral no tablet |
| `esp-8` | 32px | — (`2rem`) | Entre seções da página, margem lateral no desktop, distância do cabeçalho da página ao conteúdo |
| `esp-12` | 48px | `5` | Topo da área principal até o H1 (desktop), antes do rodapé |
| `esp-16` | 64px | — | Respiro da área de formulário no login |

Regra prática: **quanto mais relacionados, mais próximos**. Label–campo 8px; campo–campo 16px; grupo–grupo 32px; seção–seção 32 a 48px.

### 7.2 Raios

| Token | Valor | Uso |
|---|---|---|
| `raio-sm` | 4px | Badges, tags, checkbox |
| `raio-md` | 6px | **Botões, campos, selects**, itens de menu |
| `raio-lg` | 8px | **Painéis, cards, modais**, dropdowns, alertas |
| `raio-pill` | 999px | Só para contadores numéricos (ex.: "3" ao lado de "Pendências") |

Nada acima de 8px no portal. O Mural, que é vitrine, pode usar 12px.

### 7.3 Sombras (elevação)

O SIGOT separa superfícies **por borda**, não por sombra.

| Nível | Sombra | Uso |
|---|---|---|
| 0 | nenhuma (borda `cinza-200`) | Painéis, cards, tabelas, cabeçalho |
| 1 | `0 4px 12px rgba(16, 35, 28, 0.08)` | Dropdown, popover, autocomplete, toast |
| 2 | `0 16px 40px rgba(16, 35, 28, 0.16)` | Modal, menu lateral (offcanvas) |

Card **não** ganha sombra no hover. O cabeçalho do portal não tem sombra; quando a página rola, ganha só uma borda inferior `cinza-200` (já está lá por padrão).

### 7.4 Larguras de conteúdo

| Tipo de página | Largura máxima | Exemplos |
|---|---|---|
| **Padrão (listagens e painéis)** | **1200px** | Turmas, Bancas, Dashboard, Início, Match, TCCs da turma |
| **Formulário / detalhe** | **800px** (50rem) | Meu TCC, Perfil docente, Integrações, Publicar no mural, ficha do TCC |
| **Leitura / página pública** | **720px** (45rem) | Planilha do examinador, Verificar documento |
| Área do formulário de login | 400px | Login, Cadastro (cadastro: 480px) |

O cabeçalho e o rodapé vão de ponta a ponta, mas o conteúdo deles respeita a largura de 1200px.

### 7.5 Margens laterais da página

| Faixa | Margem lateral | Distância do cabeçalho ao H1 |
|---|---|---|
| Celular (< 768px) | 16px | 24px |
| Tablet (768–991px) | 24px | 32px |
| Notebook e desktop (≥ 992px) | 32px | 40px |

### 7.6 Alturas

| Elemento | Altura |
|---|---|
| Cabeçalho do portal | 64px (56px no celular) |
| Barra de navegação | 48px |
| Campo / select / botão padrão | **40px** |
| Campo / botão pequeno (`sm`) | 32px — só em tabelas e barras de filtro densas |
| Campo / botão grande (`lg`) | 48px — login, cadastro e ação principal no celular |
| Linha de tabela | mínimo 48px |
| Alvo de toque no celular | mínimo 44 × 44px |

### 7.7 Divisores e alinhamento

- Divisor = `1px solid cinza-150`. Usado entre seções de uma mesma superfície, entre linhas de tabela e no rodapé de modal. Não usar divisor e borda ao mesmo tempo no mesmo limite.
- Tudo alinha à esquerda. Exceções: números em tabela (à direita), ações de linha (à direita), estado vazio (centralizado) e login no celular.
- Ações de página ficam à direita do título; ações de formulário ficam no fim do formulário, alinhadas à direita (no celular, empilhadas com largura total e a primária em cima).

### 7.8 Proporções de layout (grade de 12 colunas do Bootstrap)

| Layout | Proporção (≥ 1200px) | Uso |
|---|---|---|
| Início | 3 / 6 / 3 | Perfil · atalhos e conteúdo · painéis |
| Conteúdo + lateral | 8 / 4 | Ficha do TCC com atas ao lado, banca com membros |
| Coluna única | 12 | Listagens, dashboard |
| Login | 7 / 5 | Imagem · formulário |

---

## 8. Estrutura do portal

### 8.1 Anatomia

```
┌──────────────────────────────────────────────────────────────────────────┐
│ (UEA) │ SIGOT                                   Maria Souza   (MS) ▾     │ ← cabeçalho (branco, 64px)
│       │ Gestão de TCC · EST                     Professora da disciplina │
├──────────────────────────────────────────────────────────────────────────┤
│  Início   Turmas   Bancas   Avaliação   Orientação ▾   Indicadores  Mural│ ← navegação (branco, 48px, borda inferior)
╞══════════════════════════════════════════════════════════════════════════╡
│                                                                          │
│   Início › Turmas › 2026/1 · TCC1                     ← breadcrumb       │
│                                                                          │
│   Alunos da turma                                    [Incluir aluno]     │ ← cabeçalho da página
│   Matrículas da turma 2026/1 · TCC1 · ECP                                │
│   ──────────────────────────────────────────────────────────────         │
│                                                                          │
│   (conteúdo)                                                             │ ← fundo cinza-50
│                                                                          │
├──────────────────────────────────────────────────────────────────────────┤
│ SIGOT · Sistema Integrado de Gestão de Orientação e TCC                  │ ← rodapé (verde-900)
│ © 2026 Universidade do Estado do Amazonas — Escola Superior de Tecnologia│
└──────────────────────────────────────────────────────────────────────────┘
```

O layout vira um componente único (`PortalLayout`) que envolve todas as rotas protegidas (seção 21). Nenhuma página interna desenha o próprio cabeçalho, menu ou rodapé.

### 8.2 Sem faixa institucional

A versão 1.0 previa uma faixa verde com o nome da universidade acima do cabeçalho. Com a logo da UEA disponível, a faixa foi **removida**: a logo no cabeçalho já identifica a instituição, como no portal Aluno On-line, e a página ganha 32px de altura útil. O verde-escuro institucional fica concentrado no **rodapé** e no **cartão do usuário**.

### 8.3 Cabeçalho

- Fundo branco. O cabeçalho e a navegação compartilham a mesma superfície branca, com um divisor `cinza-150` entre eles e borda inferior `cinza-200` no fim da navegação. Sem sombra.
- **Esquerda:** assinatura UEA + SIGOT (seção 4.1), em um link para `/` com `aria-label="SIGOT — Início"`.
- **Direita:** bloco do usuário, no mesmo arranjo do portal da UEA (texto à esquerda do avatar):
  - Nome (`first_name` + `last_name`), 0.9375rem, peso 600, alinhado à direita.
  - Abaixo, o perfil principal em 0.8125rem `cinza-700` (seção 14.2 define o rótulo).
  - Avatar: círculo de 36px com as **iniciais** em branco sobre `verde-600` (como o avatar do portal da UEA). Não há foto no sistema, então não se usa foto genérica.
  - Seta `chevron-down` de 12px; ao clicar, abre o **menu do usuário** (dropdown, seção 9.4).
- Nada de campo de busca global, sino de notificações ou seletor de idioma: essas funções não existem.

### 8.4 Cabeçalho da página

Todo conteúdo começa pelo mesmo bloco:

```
Breadcrumb (quando a página não for de primeiro nível)
H1 Título                                         [Secundária] [Primária]
Descrição curta em cinza-700 (opcional, 1 linha)
```

- O H1 e as ações ficam na mesma linha; abaixo de 768px, as ações descem para baixo da descrição.
- No máximo **uma** ação primária e **duas** secundárias. Mais que isso vai para um dropdown "Mais ações".
- O botão "Voltar" deixa de existir como padrão: o breadcrumb e o menu fazem esse papel. Em páginas de detalhe acessadas de vários lugares (ex.: `/tccs/:id`), use um link "‹ Voltar para …" acima do H1 no lugar do breadcrumb, com o nome do destino.
- Distância do cabeçalho da página ao primeiro conteúdo: 32px.

### 8.5 Área principal

- Fundo da página `cinza-50`. O conteúdo fica em **superfícies brancas** (painéis) com borda `cinza-200` e raio de 8px.
- Uma página tem, em geral, **um ou dois painéis**, não um por elemento. Exemplo de listagem: barra de filtros (faixa `cinza-100` integrada ao topo do painel) + tabela + paginação, tudo no **mesmo** painel.
- Seções dentro de um painel são separadas por H2 + 24px de espaço, ou por divisor.
- Não colocar painel dentro de painel. Não colocar card dentro de card.

### 8.6 Painéis complementares

Painéis laterais (coluna de 3 ou 4) servem para informação **de apoio** e só existem quando há dados reais da API. Formato:

```
PRAZOS                                  ← rótulo de seção (overline)
─────────────────────────────
seg., 01/12 · 23:59
Limite de notas · Turma 2026/1 TCC2
─────────────────────────────
qua., 03/12 · 14:00
Banca de Ana Lima · Sala 12
─────────────────────────────
Ver todas as bancas ›                   ← link no rodapé do painel
```

- No máximo 5 itens; o resto fica em "Ver todos".
- Cada item tem: **o quê** (corpo, peso 600), **quando/onde** (corpo pequeno) e, se necessário, um status.
- Painel sem itens mostra uma linha de texto ("Nenhuma banca agendada."), e não um estado vazio grande.

### 8.7 Rodapé

- Fundo `verde-900` (como o rodapé do portal da UEA), padding de 32px vertical, conteúdo limitado a 1200px.
- Linha 1, branco, corpo pequeno peso 600: "SIGOT · Sistema Integrado de Gestão de Orientação e Trabalhos de Conclusão de Curso".
- Linha 2, `verde-claro-escuro`, legenda: "© 2026 Universidade do Estado do Amazonas — Escola Superior de Tecnologia". O ano vem de `new Date().getFullYear()`.
- À direita (opcional): links "Mural de TCC" e "Verificar documento" (rotas públicas que existem), em `verde-claro-escuro`, sublinhados no hover. Foco com contorno `verde-claro-escuro`.
- Opcional: uma linha do grafismo de triângulos (11.4) em `verde-800` no topo do rodapé, com 12px de altura. É o único uso do grafismo dentro do portal além do cartão do usuário.
- Sem ícones de redes sociais, telefone ou endereço inventados.
- O rodapé fica sempre no fim da tela, mesmo com pouco conteúdo (layout em coluna flex com `min-height: 100vh`).

### 8.8 PublicLayout (planilha do examinador e verificação de documento)

- Sem menu. Cabeçalho branco de 64px apenas com a assinatura UEA + SIGOT (sem link para `/`, porque o visitante não tem login).
- Conteúdo com largura de 720px, centralizado, H1 com o nome da tarefa ("Planilha de avaliação", "Verificar documento").
- Rodapé igual ao do portal.

### 8.9 Mural (modo vitrine / TV)

O Mural é a única tela escura. Ele mantém o tema próprio, mas passa a usar os tokens:

| Hoje | Token |
|---|---|
| `#06140e` (fundo) | `verde-950` `#062414` |
| `#0b1f17` (cartão) | `verde-900` `#0A3520` |
| `#b9f3da`, `#d6fff0` (texto secundário) | `verde-claro-escuro` `#BFE5CB` |
| `#000` (fundo da imagem e da TV) | mantém `#000` |

O título do Mural usa a serifa (Display), com a logo da UEA (56px) à esquerda. Fora do modo TV, o cabeçalho do Mural pode usar o banner `uea-faixa.webp` recortado em faixa de 160px de altura, com a logo centralizada, como no banner original. No modo TV, os tamanhos continuam em `vw`, como já é feito.

---

## 9. Navegação

### 9.1 Decisão: menu horizontal, e não barra lateral

**Avaliação.** Cada perfil tem entre 4 e 7 destinos principais, e boa parte do trabalho é em tabelas largas (turmas, TCCs, relatórios). Uma barra lateral fixa ocuparia de 240 a 280px de largura em todas as telas por causa de poucos itens e deixaria o sistema com cara de painel administrativo, o que é o contrário do pedido. O portal da UEA, usado como referência, também organiza a navegação no topo.

**Decisão.** Menu **horizontal** abaixo do cabeçalho (≥ 992px), com até **7 itens visíveis**. Itens relacionados se agrupam em dropdown. Abaixo de 992px, o menu vira um **menu lateral recolhível** (`Offcanvas` do React Bootstrap, já disponível, sem dependência nova).

### 9.2 Itens por perfil

Os itens usam **somente rotas que existem** em `routes/AppRoutes.tsx`.

| Item do menu | Rota | ALUNO | ORIENTADOR | PROF. DISCIPLINA | COORD. CURSO |
|---|---|:-:|:-:|:-:|:-:|
| Início | `/` | ● | ● | ● | ● |
| Meu TCC | `/meu-tcc` | ● | | | |
| Turmas | `/turmas` | | | ● | |
| Orientação ▾ → Meus orientandos | `/orientandos` | | ● | ● | ● |
| Orientação ▾ → Match aluno–orientador | `/match` | (item direto "Orientadores") | ● | ● | ● |
| Bancas | `/bancas` | ● | ● | ● | ● |
| Avaliação (instrumentos) | `/instrumentos` | | | ● | |
| Indicadores | `/dashboard` | | ● | ● | ● |
| Mural ▾ → Publicar meu trabalho | `/mural/publicar` | (item direto "Mural") | | | |
| Mural ▾ → Moderação | `/mural/moderacao` | | | ● | |
| Mural ▾ → Ver mural público | `/mural-tcc` (nova aba) | ● | ● | ● | ● |

Regras:
- **Usuário com vários perfis** vê a **união** dos itens, sem repetição, sempre na ordem da tabela. Não existe seletor de perfil (o sistema não tem essa função).
- Quando um dropdown tiver **um único** item para aquele perfil, ele vira link direto.
- Os rótulos são curtos (1 ou 2 palavras). A descrição longa fica no atalho do Início.
- O menu nunca mostra item que o perfil não pode acessar. A proteção real continua no `RotaProtegida` e no backend; o menu só reflete isso.

### 9.3 Item ativo

- Ativo = rota atual começa pelo caminho do item (ex.: `/turmas/5/alunos` ativa "Turmas"). O dropdown "Orientação" fica ativo quando qualquer item dele está ativo.
- Visual: seção 5.7. Usar `NavLink` do react-router (que já aplica `aria-current="page"`).

### 9.4 Menu do usuário (dropdown no cabeçalho)

```
Maria Souza
maria@uea.edu.br
Professora da Disciplina · Orientadora
────────────────────────
Perfil acadêmico (Lattes)      → /perfil-docente   (docentes)
Integrações (Google Agenda)    → /integracoes
────────────────────────
Sair
```

Funções pessoais (perfil, integrações) ficam aqui, e não no menu principal, porque são configurações e não trabalho do dia a dia.

### 9.5 Breadcrumb

- Usado em páginas de segundo nível em diante: `Início › Turmas › 2026/1 · TCC1 › Alunos`.
- Separador "›" em `cinza-500`; itens anteriores são links `cinza-700`; o último é texto `cinza-950`, com `aria-current="page"`.
- Tamanho: corpo pequeno (0.875rem). Fica 8px acima do H1.
- O nome de um item dinâmico (turma, TCC) é o identificador legível já carregado pela página, nunca o `id` numérico.

---

## 10. Página inicial por perfil

### 10.1 Estrutura

```
≥ 1200px
┌────────────────┬──────────────────────────────────┬────────────────┐
│▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓│ Olá, Maria                       │ AGENDA         │
│▓ (MS)     ◺◸◺ ▓│ Segunda-feira, 23 de novembro    │ D S T Q Q S S  │
│▓ Maria Souza  ▓│                                  │  [23]          │
│▓ Prof. discip.▓│ ACESSO RÁPIDO                    │ qua., 25/11    │
│▓ Orientadora  ▓│ ┌────────┐ ┌────────┐ ┌────────┐ │ Banca · Ana L. │
│▓ ──────────── ▓│ │ [■]    │ │ [■]    │ │ [■]    │ │ seg., 01/12    │
│▓ Matrícula …  ▓│ │ Turmas │ │ Bancas │ │Avaliaç.│ │ Limite notas   │
│▓ Curso …      ▓│ └────────┘ └────────┘ └────────┘ │                │
│▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓│ ┌────────┐ ┌────────┐ ┌────────┐ │ ALERTAS        │
│                │ │ …      │ │ …      │ │ …      │ │ (se houver)    │
│                │ └────────┘ └────────┘ └────────┘ │                │
│                │                                  │                │
│                │ CONTEÚDO DO PERFIL               │                │
│                │ (ex.: Minhas turmas do aluno)    │                │
└────────────────┴──────────────────────────────────┴────────────────┘
       3                         6                         3
```

- Saudação: "Olá, {first_name}" em H1 (serifa) + data atual por extenso em `cinza-700`. Sem exclamação.
- **Acesso rápido:** de 4 a 6 atalhos (seção 12.6), em **três colunas** (como a grade do portal da UEA, mas sem as linhas vazias).
- **Conteúdo do perfil:** a informação mais importante daquele perfil (tabela abaixo), logo abaixo dos atalhos, sem espaço vazio entre eles.
- **Painéis:** "Agenda" e "Alertas", só com dados.

### 10.2 Cartão do usuário

Único card do Início e único bloco escuro do portal, como no Aluno On-line:

- Fundo `verde-900`, raio 8px, padding 24px, texto branco.
- **Grafismo** de triângulos da UEA (11.4) no canto superior direito, em `verde-800`, ocupando no máximo 40% da largura, `aria-hidden`. Substitui os desenhos de linha do portal original.
- Mostra **apenas** dados de `/auth/me/`:

| Campo | Origem | Exibição |
|---|---|---|
| Iniciais (avatar 56px) | `first_name`, `last_name` | círculo `verde-600` com borda 2px `verde-claro-escuro`, texto branco |
| Nome completo | `first_name` + `last_name` | H3, branco |
| Perfis | `perfis[]` | lista em texto, um por linha, `verde-claro-escuro` (sem badges) |
| Matrícula | `matricula` | rótulo `verde-claro-escuro` + valor branco peso 600, com `tabular-nums` |
| Curso | `curso_origem` | só se não for `null` |
| Unidade | — | "Escola Superior de Tecnologia" (texto fixo: o SIGOT é da EST) |
| Link | — | "Perfil acadêmico ›" (docentes), em `verde-claro-escuro`, foco com contorno `verde-claro-escuro` |

### 10.2.1 Painel "Agenda"

Inspirado na agenda do portal da UEA, mas **só com eventos reais** do SIGOT:

- Faixa da semana (Dom a Sáb) com o dia atual em quadrado `verde-600`, texto branco, raio 6px; dias com evento ganham um ponto de 4px `verde-600` abaixo do número.
- Navegação "‹ Hoje ›" com botões secundários `sm` e `aria-label` ("Semana anterior", "Próxima semana").
- Abaixo, a lista **só dos dias que têm evento**. Semana sem eventos: uma linha "Nenhum compromisso nesta semana."
- Fontes de evento: bancas (`/bancas/`, data e local) e `dt_limite_notas` das turmas, quando vierem na resposta. Nada mais.

### 10.3 Conteúdo e painéis por perfil

Tudo abaixo corresponde a funções e endpoints que já existem. **Não criar painéis para dados que a API não fornece.**

| Perfil | Atalhos (máx. 6) | Conteúdo central | Painéis laterais |
|---|---|---|---|
| **ALUNO** | Meu TCC · Orientadores (Match) · Bancas · Mural · Entrar em uma turma (abre o modal existente) | **Minhas turmas** (`/matriculas/minhas/`) em lista; situação do **Meu TCC** (`/tccs/meu/`) | Agenda (minha banca, prazo de notas da turma) |
| **ORIENTADOR** | Meus orientandos · Match · Bancas · Indicadores · Perfil acadêmico | **Meus orientandos** (`/tccs/?papel=orientando`), resumido | Alerta de sobrecarga (componente `AlertasSobrecarga` existente); Agenda (bancas em que participa) |
| **PROFESSOR_DISCIPLINA** | Turmas · Bancas · Avaliação · Indicadores · Match · Moderação do mural | **Minhas turmas** (`/turmas/`), resumo com link para a gestão | Alertas de sobrecarga; Agenda (bancas e prazos de notas das turmas) |
| **COORDENADOR_CURSO** | Indicadores · Bancas · Orientandos · Match · Perfil acadêmico | Resumo do painel de indicadores (`/dashboards/resumo/`) com link para o completo | Alertas de sobrecarga; Agenda (bancas) |

Para usuários com mais de um perfil: os atalhos são a união (sem repetição, máximo 6, priorizando a ordem do menu); o conteúdo central é o do perfil de **maior responsabilidade** (Prof. Disciplina > Coordenador > Orientador > Aluno); os painéis também são unidos, com no máximo 3.

> Observação: a mensagem atual "As funcionalidades do seu perfil ainda estão em desenvolvimento." para usuário sem perfil vira um **estado vazio** (seção 12.17), com orientação para procurar a coordenação.

---

## 11. Tela de login e páginas institucionais

*(Só diretriz; a tela não foi alterada nesta etapa.)*

### 11.1 Composição (≥ 992px)

```
┌───────────────────────────────────────┬──────────────────────────────┐
│ (UEA) Universidade do Estado          │ ◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸ │ ← grafismo UEA (verde-100)
│       do Amazonas · EST   (Onça-pintada│                              │
│                            · Panthera │          (UEA) │ SIGOT      │ ← assinatura 4.1
│                              onca)    │                              │
│                                       │       Acesse o SIGOT         │ ← Display, serifa
│      FOTOGRAFIA DA FAUNA AMAZÔNICA    │  Sistema Integrado de Gestão │
│      (onça · macaco-de-cheiro ·       │  de Orientação e TCC         │
│       papagaio; cover, 100vh)         │           ━━━━               │ ← filete ocre 40×3px
│                                       │  E-mail                      │
│                                       │  [✉ ______________________]  │
│                                       │  Senha                       │
│                                       │  [🔒 ___________________ 👁] │ ← (ícones SVG, não emoji)
│                                       │                              │
│ ▒▒ degradê verde-950 só na base ▒▒▒▒▒▒│  [         Entrar         ]  │ ← lg, largura total
│ SIGOT · Sistema Integrado de Gestão   │  Ainda não tem conta? Cadastre-se
│ de Orientação e TCC       (Foto: …)   │ ◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸◺◸ │
│                                       │  © 2026 SIGOT · UEA          │
└───────────────────────────────────────┴──────────────────────────────┘
                 7 colunas                         5 colunas
```

### 11.2 Área de autenticação

- Fundo branco; o formulário (máx. 400px) fica centralizado vertical e horizontalmente.
- Ordem: assinatura UEA + SIGOT (logo de 56px, centralizada) → título "Acesse o SIGOT" (Display) → nome completo do sistema (corpo, `cinza-700`) → filete ocre → erro (se houver) → campos → botão → link de cadastro → rodapé.
- Campos com **label visível acima** (nunca só placeholder), em texto normal (não em maiúsculas, como no SGI). Altura de 48px, fundo branco.
- **Ícone dentro do campo**, à esquerda, como no SGI: `envelope` no e-mail e `lock` na senha, 16px `cinza-600`, `aria-hidden`. Padding esquerdo do campo de 40px.
- O campo de login hoje se chama "Nome de usuário", mas é do tipo e-mail e o backend usa o e-mail como usuário. Recomenda-se o rótulo **"E-mail"** (ponto para o time decidir).
- Senha com botão "Mostrar senha" **dentro do campo**, à direita (ícone `eye`/`eye-slash`, `aria-label="Mostrar senha"` e `aria-pressed`).
- Botão "Entrar", `lg`, largura total, primário. Durante o envio: "Entrando…" + spinner, desabilitado (já existe a lógica).
- Erro de autenticação: alerta de erro acima dos campos, com `role="alert"`, texto atual ("E-mail ou senha incorretos.").
- **Recuperação de senha:** não existe no backend. **Não exibir** o link "Esqueci minha senha" até a função existir. Quando existir, ele fica alinhado à direita, logo abaixo do campo de senha.
- Rodapé da área: legenda `cinza-600` "© 2026 SIGOT · Universidade do Estado do Amazonas".

### 11.3 Área visual: fauna amazônica

As três fotografias da fauna amazônica são a "foto regional" do SIGOT, no papel que o rio com o barco tem no SGI. Animais conhecidos da região comunicam a Amazônia na hora, sem depender de um lugar específico.

| Arquivo | Espécie (etiqueta) | Enquadramento (`object-position`) | Observação |
|---|---|---|---|
| `onca-pintada.webp` | Onça-pintada · *Panthera onca* | `30% 45%` (rosto à esquerda) | Fundo escuro: a mais legível para os textos sobrepostos |
| `macaco-de-cheiro.webp` | Macaco-de-cheiro · *Saimiri* sp. | `62% 35%` (rosto à direita do centro) | Tons quentes, conversa com o ocre |
| `papagaio.webp` | Papagaio-do-mangue · *Amazona amazonica* | `45% 30%` (cabeça e corpo) | Verde predominante, conversa com a paleta |

**Regras de exibição:**

- **Uma foto por visita**, escolhida ao acaso quando a página carrega e guardada no `sessionStorage`, para não trocar a cada erro de senha ou re-renderização. **Sem carrossel automático**: troca de imagem com o usuário digitando distrai e pesa.
- `object-fit: cover`, ocupando 100% da altura da janela, com o `object-position` da tabela para o animal nunca ser cortado.
- **Cores naturais, sem véu geral** (como no SGI). Só um degradê **na base**, para o texto: `linear-gradient(to top, rgba(6,36,20,0.85) 0%, rgba(6,36,20,0.4) 25%, rgba(6,36,20,0) 45%)`, e um mais leve **no topo**, para a logo: `linear-gradient(to bottom, rgba(6,36,20,0.55) 0%, rgba(6,36,20,0) 22%)`. São as únicas exceções à regra "sem gradientes", porque têm função (contraste).
- **Canto superior esquerdo:** logo da UEA (48px) + "Universidade do Estado do Amazonas" / "Escola Superior de Tecnologia" em branco, sans 0.8125rem peso 600. Margem de 32px.
- **Canto superior direito:** **etiqueta da espécie**, no papel da etiqueta de local do SGI: pílula com borda 1px `rgba(255,255,255,0.7)`, fundo `rgba(6,36,20,0.45)`, texto branco 0.8125rem, nome popular em peso 600 + nome científico em itálico.
- **Canto inferior esquerdo:** "SIGOT · Sistema Integrado de Gestão de Orientação e TCC" em branco, sans 1.125rem peso 600.
- **Canto inferior direito:** etiqueta "Foto: {autor}" no mesmo estilo, com ícone `camera`. **Só aparece se a autoria estiver registrada** (ver abaixo).
- A imagem é decorativa: `alt=""`. O nome da espécie fica em HTML na etiqueta, então o leitor de tela lê a informação útil.
- Formato `.webp`, 1280px de largura, ~100–140 KB cada (já otimizadas em `assets/login/`). Importar pelo Vite (`import onca from '../assets/login/onca-pintada.webp'`) para ganhar cache com hash.
- **Origem e licença:** as fotos foram fornecidas pelo time. Antes da entrega, **registrar a origem e o autor de cada uma** (ex.: banco de imagens livre) em um comentário junto à lista de fotos no código, para preencher a etiqueta de crédito e confirmar que a licença permite o uso. Foto sem licença confirmada é trocada.
- Novas fotos só de **fauna ou paisagem amazônica**, no mesmo padrão: animal como assunto principal, fundo desfocado, sem pessoas, sem marcas d'água, mínimo de 1280px de largura.
- **Sem foto (falha no carregamento):** a área visual usa `verde-900` liso com o grafismo da seção 11.4 em `verde-800`. O layout não depende da foto.

### 11.4 Elementos decorativos (uso discreto)

- **Grafismo de triângulos da UEA** (no lugar das escamas do SGI): faixa de triângulos alternados (um vazado apontando para baixo, um cheio apontando para cima) entre duas linhas horizontais, redesenhada em SVG a partir do banner da universidade (`uea-faixa.webp`). No formulário, uma faixa de 24px de altura no **topo** e outra na **base** da coluna, em `verde-100`, `aria-hidden`. Nunca atrás dos campos.
- **Filete ocre:** 40 × 3px, `ocre-600`, abaixo do subtítulo.
- O grafismo também aparece no cartão do usuário (10.2) e, opcionalmente, no topo do rodapé (8.7). **Não** é usado em mais nenhum lugar do portal.
- Nada de ilustração, mascote, ícones flutuantes ou gradiente no fundo do formulário. As fotos dos animais ficam **só** na área visual do login e do cadastro, nunca nas páginas internas nem como ícone.

### 11.5 Adaptação

| Faixa | Comportamento |
|---|---|
| ≥ 1200px | 7/5, como no desenho |
| 992–1199px | 6/6; legenda inferior reduzida a 1rem; etiqueta de crédito some (o crédito vai para o `title` da área) |
| 768–991px (tablet) | Empilhado: a foto vira uma **faixa superior de 280px**, com o `object-position` da tabela (o animal continua visível), logo da UEA e etiqueta da espécie sobre ela; o formulário fica abaixo, centralizado, com 480px |
| < 768px (celular) | Faixa superior de **160px** com a foto e o degradê; só a logo da UEA (40px) sobre ela. Abaixo, formulário em fundo branco com margens de 24px, campos e botão de 48px e largura total. A etiqueta da espécie vira legenda pequena `cinza-600` no fim da página |
| Altura < 600px (paisagem) | O formulário rola; a imagem continua fixa |

### 11.6 Cadastro e demais páginas institucionais

- `/cadastro` usa a **mesma composição**, com o formulário em 480px. Se o formulário passar da altura da tela, só a coluna do formulário rola.
- Título "Criar conta", subtítulo "Preencha seus dados para acessar o SIGOT", link "Já tem conta? Entrar".
- Campos agrupados em seções (Dados pessoais / Acesso) quando passarem de 6.

---

## 12. Componentes

Todos os componentes partem do React Bootstrap. O visual muda por **tokens CSS** (seção 18), não trocando a biblioteca.

### 12.1 Botões

| Variante | React Bootstrap | Quando usar |
|---|---|---|
| **Primário** | `variant="primary"` | A ação principal da região: "Salvar", "Nova turma", "Agendar banca", "Entrar". **Uma por região** |
| **Secundário** | `variant="outline-secondary"` (com tokens) | Ações alternativas: "Cancelar", "Limpar", "Exportar CSV" |
| **Terciário (link)** | `variant="link"` | Ações de baixo peso em linha ou rodapé de painel: "Ver todas", "Copiar código" |
| **Perigo** | `variant="danger"` | **Só** no botão de confirmação de ação destrutiva, dentro do modal de confirmação |
| **Perigo leve** | `variant="outline-danger"` | Ação destrutiva que abre confirmação: "Inativar", "Remover", "Cancelar TCC" |
| Somente ícone | `variant="link"` + ícone + `aria-label` | Ações de linha em tabela densa, fechar, mostrar senha. Sempre com tooltip |

**Não usar:** `success`, `info`, `warning`, `light`, `dark` em botões. Hoje "Nova Turma" usa `success` e deve passar a usar `primary`.

Anatomia: altura 40px; padding horizontal 16px; raio 6px; ícone (opcional) de 16px à esquerda do texto, com 8px de distância; peso 600. Ordem: **secundária à esquerda, primária à direita** (no desktop); no celular, empilhadas com a primária em cima.

Rótulos: verbo + objeto quando houver ambiguidade ("Salvar turma", "Agendar banca"); "Salvar" basta dentro de um modal com título claro.

### 12.2 Campos (input, textarea, select)

- Label sempre visível **acima**, 8px de distância, peso 600. Use `Form.Group controlId` para ligar label e campo.
- Campo obrigatório: asterisco `*` em `#B42318` após o label + `aria-required`. No topo do formulário: "Campos com * são obrigatórios." (legenda).
- Texto de ajuda abaixo do campo (`Form.Text`), corpo pequeno `cinza-700`, ligado por `aria-describedby`.
- Borda `cinza-500` (contraste 3:1); fundo branco; raio 6px; altura 40px.
- **Foco:** borda `verde-600` + anel `0 0 0 3px rgba(27,107,77,0.25)`.
- **Erro:** borda `#B42318`, mensagem abaixo com ícone de erro (`Form.Control.Feedback type="invalid"`), `aria-invalid="true"`. A mensagem vem do backend (campo `campo` do `ErroDeRegra`) ou do UC, sem reescrever.
- **Desabilitado:** fundo `cinza-100`, texto `cinza-600`, borda `cinza-300`.
- **Somente leitura:** sem borda; mostrar como texto (par rótulo–valor), não como campo travado.
- Placeholder só como exemplo de formato (`AAAA`, `XXXX-XXXX`), nunca no lugar do label.
- `textarea` de justificativa, resumo e ata: mínimo 4 linhas, com contador de caracteres se houver limite.
- Select: mesmo visual do input; a primeira opção de filtro é "Todos"; em formulário é "Selecione…".
- Campos de código (acesso da turma, verificação) usam a fonte mono e letras maiúsculas.

### 12.3 Formulários

- **Uma coluna** por padrão. Duas colunas só para campos curtos e relacionados (Ano + Período; Data + Hora). Nunca três colunas em formulário de modal.
- Largura do campo proporcional ao conteúdo esperado (ano: 8rem; código: 12rem; título: 100%).
- Agrupar com `<fieldset>` + `<legend>` (estilo H3) quando houver mais de 6 campos.
- Barra de ações no fim, alinhada à direita, separada por divisor (em página) ou no `Modal.Footer` (em modal).
- **Erros de envio:** alerta de erro no topo do formulário **e** erro no campo, quando o backend indicar o campo. O foco vai para o primeiro campo com erro.
- **Sucesso:** toast + fechar modal ou voltar à lista (seção 12.11).
- **Concorrência (409 de `ts_modificacao`):** alerta de aviso no topo com a mensagem do UC e botão "Recarregar dados".
- Auto-save (planilha do UC_009): indicador discreto ao lado do título: "Salvando…" → "Salvo às 14:32" (`cinza-700`) → "Não foi possível salvar" (erro + "Tentar novamente").

### 12.4 Painéis (superfícies)

O "painel" é a superfície padrão de conteúdo: fundo branco, borda `cinza-200`, raio 8px, **sem sombra**, padding de 24px (16px no celular). Pode ter cabeçalho próprio (H2 + ações à direita) separado do corpo por divisor.

### 12.5 Cards

Card é um **item de uma coleção** ou uma **unidade independente** que pode ser lida sozinha.

**Usar card para:**
- Cartão do usuário no Início.
- Turmas do aluno ("Minhas turmas"), em grade, quando forem até 6.
- Itens do mural (vitrine e moderação).
- Orientadores sugeridos no Match (cada um é uma unidade com nome, compatibilidade e carga).
- Indicadores numéricos do dashboard (até 4 por linha).

**Não usar card para:**
- Envolver uma tabela, um formulário de filtros ou um único texto: use **painel**.
- Cada atalho do Início com botão dentro: use **atalho** (12.6).
- Cada seção de uma ficha de detalhe: use seções com H2 dentro de um painel.

Anatomia: borda `cinza-200`, raio 8px, padding 20px, sem sombra. Se o card inteiro for clicável, ele é um link (`<a>`/`Link`) com hover `verde-50` + borda `verde-300` e **não** tem botões dentro.

### 12.6 Atalhos

Mesmo formato dos atalhos do portal da UEA (ícone em quadrado verde + nome), com rótulo mais legível:

```
┌──────────────────┐
│ ┌──┐             │  ← quadrado 36px verde-600, raio 6px, ícone branco 20px
│ └──┘             │
│                  │
│ Bancas           │  ← corpo 0.9375rem, peso 600, cinza-950 (até 2 linhas)
│ examinadoras     │
└──────────────────┘
```

- Elemento: `Link` com toda a área clicável; altura mínima de 112px; padding de 16px; borda `cinza-200`; raio 8px; fundo branco; sem sombra.
- **Sem descrição visível.** O rótulo precisa se explicar sozinho ("Meu TCC", "Bancas examinadoras", "Perfil acadêmico"). Se um atalho precisar de aviso (ex.: docente sem Lattes), o aviso vai para o painel de alertas, não para o atalho.
- Hover: fundo `verde-50`, borda `verde-300`; o quadrado do ícone passa a `verde-700`. Foco: contorno padrão.
- Grade automática com largura mínima de 140px por atalho (`repeat(auto-fill, minmax(140px, 1fr))`): 4 por linha na coluna central do desktop; **2 colunas** no celular. A lista por perfil fica em `pages/inicio/atalhos.ts`.
- Ícones da mesma família e do mesmo tamanho em todos os atalhos (seção 13).
- O atalho que abre o Mural público indica nova aba com o ícone `box-arrow-up-right` (12px) e o texto oculto "(abre em nova aba)".

### 12.7 Tabelas

- Ficam dentro de um painel, ocupando toda a largura (o painel não tem padding lateral nas bordas da tabela; as células têm 16px).
- Cabeçalho: fundo `cinza-100`, texto 13px peso 600 `cinza-700`, sem maiúsculas.
- Linhas: altura mínima de 48px, divisor `cinza-150`, **sem bordas verticais**, **sem listras (zebra)**.
- Hover `verde-50` **só** se a linha inteira for clicável (e então ela leva ao detalhe).
- Alinhamento: texto à esquerda; números, notas e datas à direita com `tabular-nums`; status no centro ou à esquerda, sempre na mesma posição em todas as tabelas.
- **Coluna de ações** à direita, cabeçalho "Ações" visualmente oculto (`visually-hidden`). No máximo **2 ações visíveis** (botões `sm` link/outline); o resto vai para um dropdown com o ícone `three-dots-vertical` e `aria-label="Mais ações para {nome}"`.
- No máximo **um badge de status por linha**.
- Valor vazio: travessão "—" em `cinza-600` (nunca "null", "undefined" ou célula em branco).
- Texto longo (título do TCC): uma linha com reticências e o texto completo no `title`, ou duas linhas no máximo.
- Ordenação (quando houver): ícone de seta ao lado do cabeçalho + `aria-sort`.
- `<caption>` oculto descrevendo a tabela, para leitor de tela.
- Celular: ver seção 15.4.

### 12.8 Listas

- `ListGroup` sem bordas laterais, dentro de um painel; divisor `cinza-150` entre os itens; padding de 12px 16px.
- Item = título (peso 600) + metadados (corpo pequeno) + ação ou status à direita.
- Usada em: painéis laterais, membros da banca, atas de orientação, tags de área de interesse e versão celular das tabelas.

### 12.9 Filtros

```
┌───────────────────────────────────────────────────────────────────┐
│ Ano letivo   Período      Curso       Nível                       │ ← faixa cinza-100 no topo do painel
│ [2026]       [Todos ▾]    [Todos ▾]   [Todos ▾]   [Pesquisar] Limpar│
├───────────────────────────────────────────────────────────────────┤
│ 12 turmas encontradas                                             │ ← contagem, corpo pequeno
│ (tabela)                                                          │
```

- A barra de filtros fica **no topo do mesmo painel** da tabela, em faixa `cinza-100`, com padding de 16px. Não é um card separado.
- Campos e botões `sm` (32px) **ou** padrão (40px), mas o mesmo tamanho em todas as listagens. Padrão do SIGOT: **40px**.
- Botão "Pesquisar" primário; "Limpar" como link. Se a lista filtra ao mudar o select (como em Bancas), não há botão "Pesquisar".
- Mostrar a contagem de resultados abaixo da barra.
- Até 4 filtros visíveis; mais que isso vai para "Mais filtros" (recolhível).
- Celular: os filtros ficam recolhidos sob um botão "Filtros (2)" com a quantidade de filtros ativos.

### 12.10 Modais

| Tamanho | Largura | Uso |
|---|---|---|
| `sm` | 400px | Confirmação simples |
| padrão | 560px | Formulários curtos (turma, ata, auto-inscrição, cancelar TCC) |
| `lg` | 800px | Formulários longos (agendar banca, instrumento de avaliação com tabela de critérios) |

- Cabeçalho: título em estilo H2 + botão fechar. Sem divisor sob o cabeçalho (o espaço separa); com divisor acima do rodapé.
- Corpo: padding de 24px, rolagem interna quando passar da altura da tela (`scrollable`).
- Rodapé: `[Cancelar]` (secundário) à esquerda de `[Ação]` (primário ou perigo), alinhados à direita.
- No celular (< 576px): `fullscreen="sm-down"`.
- Fechar com Esc e clique fora, **exceto** quando houver dados digitados (então `backdrop="static"`) e durante o envio.
- O foco vai para o primeiro campo ao abrir e volta para o botão que abriu ao fechar (o React Bootstrap já faz isso).
- Não abrir modal sobre modal. Se precisar (ex.: cadastrar examinador externo dentro de "Agendar banca"), troque o conteúdo do modal ou use um painel recolhível dentro dele.

### 12.11 Confirmações

Para ações destrutivas ou irreversíveis (inativar turma, remover matrícula, cancelar TCC, substituir orientador, submeter planilha, consolidar notas):

- Modal `sm` ou padrão.
- **Título em forma de pergunta com o objeto:** "Inativar a turma 2026/1 · TCC1?"
- Corpo: a consequência em uma ou duas frases, com o texto do UC quando houver.
- Se o UC exigir justificativa, ela é um campo obrigatório no próprio modal.
- Botões: `[Cancelar]` + `[Inativar turma]` (perigo, verbo + objeto). Nunca "Sim/Não" ou "OK".
- Ações irreversíveis de alto impacto (submeter planilha, consolidar) usam primário, não perigo, porque não são destrutivas; mas exigem confirmação do mesmo jeito.

### 12.12 Dropdowns e menus

- Painel branco, borda `cinza-200`, raio 8px, elevação 1, padding vertical de 4px.
- Item: 40px de altura, padding de 8px 12px, ícone opcional de 16px; hover `verde-50`.
- Item destrutivo no fim, separado por divisor, texto `#B42318`.
- Abrem alinhados à direita do gatilho quando o gatilho estiver na metade direita da tela.

### 12.13 Badges de status

Padrão único: **badge suave** (fundo claro + texto escuro + ponto de 6px na cor sólida), raio 4px, 0.75rem peso 600, padding 2px 8px.

```
● Agendada      ● Concluída      ● Devolvida para ajuste      ● Cancelada
  (info)          (sucesso)        (aviso)                      (neutro)
```

**Mapeamento oficial** (substitui os mapas espalhados em `BancasPage`, `AtasTcc`, `AssiduidadePage`, `MatchPage`):

| Domínio | Valor | Tom |
|---|---|---|
| Banca | AGENDADA | Informação |
| Banca | EM_ANDAMENTO | Aviso |
| Banca | CONCLUIDA | Sucesso |
| Banca | CANCELADA | Neutro |
| Resultado | APROVADO | Sucesso |
| Resultado | APROVADO_COM_RESSALVAS | Aviso |
| Resultado | REPROVADO | Erro |
| Ata | PENDENTE_VALIDACAO | Neutro |
| Ata | VALIDADA | Sucesso |
| Ata | DEVOLVIDA_AJUSTE | Aviso |
| Assiduidade | REGULAR / ATENCAO / CRITICO | Sucesso / Aviso / Erro |
| Instrumento | vigente / não vigente | Sucesso / Neutro |
| Mural | publicado / não publicado | Sucesso / Neutro |
| Turma / registro | inativo | Neutro |
| Nível | TCC1 / TCC2 | **texto simples**, não badge |

**Compatibilidade do Match não é status de sucesso/erro**, é intensidade. Ela usa a escala verde: ALTA = fundo `verde-600`, texto branco; MÉDIA = fundo `verde-100`, texto `verde-800`; BAIXA = fundo `cinza-100`, texto `cinza-700`; NENHUMA = borda `cinza-300`, texto `cinza-700`.

Regras: no máximo um badge de status por item; o texto do badge é o nome legível ("Devolvida para ajuste"), nunca a constante; tags de área de interesse **não** são badges de status (usam o estilo de tag: borda `cinza-300`, fundo branco, raio 4px).

### 12.14 Alertas (feedback dentro da página)

- Fundo suave da cor semântica, **borda esquerda de 4px** na cor sólida, sem borda nos outros lados, raio 8px, padding de 12px 16px.
- Ícone de 20px à esquerda (`check-circle`, `exclamation-triangle`, `x-circle`, `info-circle`).
- Título opcional (peso 600) + texto. Texto com a mensagem do UC.
- Uso: erro que impede a página de funcionar, erro de envio de formulário, aviso persistente (sobrecarga, concorrência, prazo encerrado).
- Erro usa `role="alert"`; os demais, `role="status"`.
- **Não usar alerta para lista vazia** (use estado vazio) nem para sucesso de ação simples (use toast).

### 12.15 Notificações (toasts)

- Para **sucesso de ações** ("Turma cadastrada com sucesso." – mensagem do UC) e avisos que não bloqueiam.
- Posição: canto inferior direito (desktop) e topo, com largura total menos 16px (celular).
- Painel branco, borda `cinza-200`, borda esquerda de 4px na cor semântica, elevação 1, largura de 360px.
- Some em **5s** (sucesso) ou fica até ser fechado (erro). Pausa ao passar o mouse.
- No máximo 3 empilhados. `aria-live="polite"`.
- Implementação com `Toast`/`ToastContainer` do React Bootstrap (já incluídos, sem dependência nova), em um contexto único.

### 12.16 Tooltips

- Só para **botões de ícone**, abreviações e valores truncados. Nunca para informação essencial ou em campos de formulário (use texto de ajuda).
- Fundo `cinza-950`, texto branco 0.8125rem, raio 4px, atraso de 300ms para aparecer.
- Devem aparecer também no foco por teclado (o `OverlayTrigger` precisa de `trigger={['hover','focus']}`).

### 12.17 Estados de carregamento, vazio, erro e sucesso

| Estado | Padrão |
|---|---|
| **Carregando lista/tabela** | Esqueleto (`Placeholder` do React Bootstrap) com 3 a 5 linhas no formato da tabela; `aria-busy="true"` no painel |
| **Carregando página de detalhe** | Esqueleto do título + 2 blocos de texto |
| **Carregando ação** | Spinner de 16px **dentro do botão** + texto no gerúndio ("Salvando…"); botão desabilitado |
| **Verificando login (`RotaProtegida`)** | Tela branca com a assinatura UEA + SIGOT e um spinner discreto centralizado |
| **Vazio** | Centralizado no painel: ícone de 40px `cinza-500` + título H3 ("Nenhuma turma encontrada") + texto em `cinza-700` com o próximo passo + ação primária, se houver ("Nova turma"). Mensagens do UC têm prioridade |
| **Vazio por filtro** | "Nenhum resultado para os filtros aplicados." + link "Limpar filtros" |
| **Erro ao carregar** | Estado vazio com ícone `exclamation-octagon` em `#B42318`, mensagem e botão "Tentar novamente" |
| **Sem permissão (403)** | Página com H1 "Acesso não permitido", texto explicativo e link "Ir para o Início" — dentro do layout do portal |
| **Sucesso** | Toast (12.15). Após criar um registro, ele aparece destacado na lista (fundo `verde-50` por 2s) |

### 12.18 Breadcrumbs

Ver seção 9.5. Componente `Breadcrumb` do React Bootstrap, com o separador "›" definido por CSS (`--bs-breadcrumb-divider: '›'`).

### 12.19 Paginação

```
Mostrando 21–40 de 57 turmas              ‹ Anterior  1  [2]  3  Próxima ›
```

- Abaixo da tabela, dentro do painel, separada por divisor; padding de 12px 16px.
- Esquerda: contagem ("Mostrando 21–40 de 57"). Direita: anterior / números / próxima.
- Página atual: fundo `verde-600`, texto branco, `aria-current="page"`. Demais: texto `cinza-950`, sem borda, hover `verde-50`.
- Mais de 7 páginas: `1 … 4 5 6 … 12`.
- Celular: só "‹ Anterior · Página 2 de 3 · Próxima ›".
- Envolver em `<nav aria-label="Paginação">`.

### 12.20 Abas

`Tabs` com estilo de sublinhado (barra inferior de 3px `verde-600` na ativa), sem caixa em volta. Usar quando a mesma entidade tem visões diferentes (ex.: dashboard: painel / relatórios). Não usar abas para etapas sequenciais.

### 12.21 Indicadores (dashboard)

- Card de indicador: rótulo de seção (overline) + número grande em serifa + variação ou complemento em corpo pequeno.
- No máximo 4 por linha. Sem ícones grandes coloridos ao lado do número.
- Gráficos de barra seguem 5.8.

### 12.22 Pares rótulo–valor (fichas de detalhe)

Para ficha do TCC, detalhes da banca, dados da turma:

```
Título                 Sistema de recomendação de orientadores…
Orientador             Prof. João Lima
Situação               ● Em andamento
```

Grade de 2 colunas (rótulo 30% em `cinza-700` corpo pequeno peso 600; valor 70% em corpo). No celular, o rótulo fica acima do valor. Usar `<dl>`, `<dt>`, `<dd>`.

---

## 13. Ícones

### 13.1 Decisão

- **Família única:** desenho no estilo **Bootstrap Icons** (MIT), coerente com o React Bootstrap: traço de 1.5px, cantos arredondados, monocromático.
- **Sem dependência nova nesta etapa.** Quando os ícones forem implementados, há duas opções (decisão do time):
  1. **Recomendada:** um componente local `components/ui/Icone.tsx` com os caminhos SVG dos ~30 ícones usados (copiados do Bootstrap Icons, com o aviso de licença MIT no arquivo). Sem pacote novo.
  2. Instalar o pacote `bootstrap-icons` (exige autorização para adicionar dependência).
- **Nunca** usar emoji, caracteres Unicode decorativos (✓ ✗ ● ★) ou imagens PNG como ícone de interface. O ponto do badge (12.13) é desenhado em CSS.
- O `public/icons.svg` atual é do template do Vite (ícones de redes sociais) e não faz parte do sistema.

### 13.2 Tamanhos e cor

| Tamanho | Uso |
|---|---|
| 16px | Dentro de botões, menus, itens de lista, links |
| 20px | Alertas, toasts, cabeçalho de painel |
| 24px | Atalhos do Início |
| 40px | Estados vazios |

Cor: `currentColor` (herda do texto). Nos atalhos, `verde-600`. Em estados vazios, `cinza-500`.

### 13.3 Vocabulário (um ícone por conceito, sempre o mesmo)

| Conceito | Ícone (nome no Bootstrap Icons) |
|---|---|
| Início | `house` |
| Meu TCC / TCC | `journal-text` |
| Turmas | `people` |
| Alunos / matrícula | `person-plus` (incluir), `person` |
| Orientação / orientandos | `mortarboard` |
| Match | `diagram-3` |
| Bancas | `calendar-event` |
| Avaliação / instrumentos | `clipboard-check` |
| Atas | `journal-check` |
| Assiduidade | `activity` |
| Indicadores | `bar-chart` |
| Relatório / exportar | `file-earmark-arrow-down` |
| Mural | `easel` |
| Perfil acadêmico / Lattes | `person-badge` |
| Integrações / Google Agenda | `calendar-plus` |
| Verificar documento | `patch-check` |
| Sair | `box-arrow-right` |
| Nova aba | `box-arrow-up-right` |
| Adicionar | `plus-lg` |
| Editar | `pencil` |
| Inativar / remover | `slash-circle` / `x-lg` |
| Copiar | `copy` |
| Mais ações | `three-dots-vertical` |
| Filtros | `funnel` |
| Buscar | `search` |
| Sucesso / aviso / erro / informação | `check-circle` / `exclamation-triangle` / `x-circle` / `info-circle` |
| Mostrar / ocultar senha | `eye` / `eye-slash` |
| Campo de e-mail / senha (login) | `envelope` / `lock` |
| Crédito da foto | `camera` |
| Semana anterior / próxima (agenda) | `chevron-left` / `chevron-right` |
| Menu (celular) | `list` |

### 13.4 Regras

- Ícone acompanhado de texto: `aria-hidden="true"`.
- Ícone sozinho: o botão tem `aria-label` e tooltip.
- Itens do menu principal **sem** ícone no desktop (o texto basta e fica mais limpo); **com** ícone no menu lateral do celular.

---

## 14. Adaptação aos perfis

### 14.1 O que é igual para todos

Cores, tipografia, cabeçalho, menu (o formato), componentes, estados, rodapé e posição das ações. **Não existe cor por perfil** (ex.: aluno azul, professor verde). Isso fragmentaria a identidade e confundiria quem tem dois perfis.

### 14.2 O que varia

| Aspecto | Como varia |
|---|---|
| Itens do menu | Tabela da seção 9.2 |
| Atalhos do Início | Tabela da seção 10.3 |
| Conteúdo central e painéis do Início | Tabela da seção 10.3 |
| Ações de página | Aparecem só se o perfil tem permissão (ex.: "Nova turma" só para o Prof. Disciplina). Quem só consulta vê a mesma tela **sem** os botões, e não com os botões desabilitados |
| Título de páginas compartilhadas | "Bancas examinadoras" (Prof. Disciplina) e "Minhas bancas" (demais), como já acontece |
| Rótulo do perfil no cabeçalho | Ver abaixo |

**Rótulos de exibição dos perfis** (as constantes do backend não aparecem na tela):

| Constante | Exibição |
|---|---|
| `ALUNO` | Aluno |
| `ORIENTADOR` | Orientador |
| `PROFESSOR_DISCIPLINA` | Professor da disciplina |
| `COORDENADOR_CURSO` | Coordenador de curso |

No cabeçalho aparece o perfil de maior responsabilidade (ordem da seção 10.3); se houver outros, "+1" em `cinza-600` com a lista completa no `title` e no menu do usuário.

### 14.3 Consulta × gestão

Coordenador e orientador **consultam** turmas e matrículas (decisão de escopo nº 2). As telas de consulta usam o mesmo componente da tela de gestão, sem a coluna de ações e sem botões de criação. Assim, a consistência se mantém sem duplicar telas.

---

## 15. Responsividade

### 15.1 Faixas

| Faixa | Breakpoint Bootstrap | Largura |
|---|---|---|
| Celular | `xs`, `sm` | < 768px |
| Tablet | `md` | 768–991px |
| Notebook | `lg`, `xl` | 992–1399px |
| Desktop | `xxl` | ≥ 1400px |

Abordagem: projetar primeiro para notebook (o uso principal, em laboratório e em casa), conferir no celular (o aluno consulta pelo telefone) e só então ajustar o desktop largo (que só ganha mais margem, não mais colunas).

### 15.2 Estrutura por faixa

| Elemento | Celular | Tablet | Notebook | Desktop |
|---|---|---|---|---|
| Cabeçalho | 56px: botão de menu (`list`) · logo UEA 32px + "SIGOT" · avatar | 64px: menu · assinatura completa · avatar + nome | 64px completo | igual |
| Navegação | `Offcanvas` à esquerda, com bloco do usuário no topo e itens com ícone | `Offcanvas` | horizontal | horizontal |
| Breadcrumb | só o nível anterior: "‹ Turmas" | completo | completo | completo |
| Margem lateral | 16px | 24px | 32px | 32px (conteúdo limitado a 1200px) |
| Início | 1 coluna (ordem 15.3) | 2 colunas (8 + 4) | 3 colunas no `xl`; 2 no `lg` | 3 colunas |
| Ações da página | abaixo do título; a primária com largura total; as demais em "Mais ações" | ao lado do título | ao lado do título | ao lado do título |
| Modais | tela cheia | centralizados | centralizados | centralizados |
| Rodapé | texto empilhado, centralizado | uma linha | uma linha | uma linha |

### 15.3 Início no celular — ordem do conteúdo

1. Cartão do usuário (como no portal da UEA; enquanto não houver cabeçalho com menu do usuário, é nele que ficam "Sair" e os links da conta).
2. Saudação (H1 menor: 1.5rem).
3. **Alertas** (sobrecarga), se houver.
4. Atalhos (2 colunas).
5. Conteúdo central do perfil.
6. Agenda.

### 15.4 Tabelas no celular

- **Tabelas de registro** (turmas, TCCs, bancas, alunos, atas): abaixo de 768px, viram **lista de cartões compactos**: título da linha em peso 600, 2 ou 3 metadados em corpo pequeno, status no canto superior direito e o menu "Mais ações". Toque no item abre o detalhe.
- **Tabelas de dados** (relatórios do UC_010, critérios do instrumento, planilha de notas): mantêm a tabela com rolagem horizontal (`responsive`), primeira coluna fixa (`position: sticky`) e uma sombra interna na borda para indicar que há mais conteúdo.

### 15.5 Formulários e filtros no celular

- Uma coluna; campos e botões com 48px de altura; botões com largura total, primária em cima.
- Teclado adequado: `inputMode="numeric"` em ano e notas, `type="email"`, `autoComplete` correto.
- Filtros recolhidos atrás do botão "Filtros (n)".

### 15.6 Cards e painéis

- Grades de card: 3 por linha (notebook), 2 (tablet), 1 (celular).
- Padding de painel: 24px → 16px no celular.
- Painéis laterais descem para baixo do conteúdo principal (nunca somem, se tiverem informação útil).

---

## 16. Acessibilidade

Meta: **WCAG 2.2 nível AA**.

### 16.1 Contraste

- Texto normal ≥ 4.5:1; texto grande (≥ 24px, ou ≥ 18.66px em negrito) ≥ 3:1; bordas de campos, ícones informativos e foco ≥ 3:1. A paleta da seção 5 já respeita isso; os valores estão nas tabelas.
- `cinza-600` é o texto mais claro permitido. `cinza-500`, `verde-500`, `verde-300` e `ocre-600` **não** são cores de texto.
- Texto sobre fotografia só com o véu da seção 11.3.

### 16.2 Estrutura e semântica

- `<html lang="pt-BR">` e `<title>` por página: "Turmas · SIGOT".
- Marcos: `<header>`, `<nav aria-label="Principal">`, `<main id="conteudo">`, `<footer>`.
- **Link "Ir para o conteúdo"** como primeiro elemento da página, visível ao receber foco.
- Um `<h1>` por página; hierarquia sem saltos.
- Listas como `<ul>`/`<ol>`; fichas como `<dl>`; tabelas com `<th scope>` e `<caption>`.
- Botão que navega é `Link`; link que executa ação é `button`. Nada de `div` clicável.

### 16.3 Teclado e foco

- Tudo funciona só com teclado: Tab, Shift+Tab, Enter, Espaço, Esc e setas em menus.
- **Foco visível sempre:** `outline: 2px solid #006931; outline-offset: 2px` em todos os elementos interativos (`:focus-visible`). Sobre fundo escuro (rodapé, cartão do usuário, foto do login), o contorno é `#BFE5CB`.
- Nunca usar `outline: none` sem substituto.
- Ordem de foco igual à ordem visual.
- Modais e o menu lateral prendem o foco e devolvem ao fechar.
- Ao trocar de página, o foco vai para o `<h1>` (ou para o `<main>`), e o título da aba é atualizado.

### 16.4 Formulários

- Todo campo tem `<label>` associado. Placeholder não é label.
- Obrigatório: `*` + `aria-required` + legenda explicando o asterisco.
- Erro: `aria-invalid`, mensagem ligada por `aria-describedby`, foco no primeiro campo com erro e resumo no alerta do topo.
- `autoComplete` correto (`email`, `current-password`, `new-password`, `given-name`, `family-name`).

### 16.5 Feedback e status

- **Nenhuma informação só por cor:** o badge tem texto; o alerta tem ícone e texto; o campo com erro tem mensagem.
- Mensagens dinâmicas: `role="alert"` para erro; `role="status"`/`aria-live="polite"` para sucesso, carregamento e auto-save.
- Carregamento: `aria-busy="true"` na região.

### 16.6 Ícones e imagens

- Ícone decorativo ou com texto ao lado: `aria-hidden="true"`.
- Botão só com ícone: `aria-label` com verbo + objeto ("Remover Maria Souza da banca").
- Fotografia do login: `alt=""` (decorativa) com o texto institucional em HTML.
- Imagens do mural: o `alt` descreve o trabalho; o QR code tem `alt="QR code do artigo"` e o link também em texto (já existe).

### 16.7 Toque e zoom

- Alvos de toque com no mínimo 44 × 44px no celular, com 8px entre alvos.
- O layout funciona com zoom de 200% e largura de 320px sem rolagem horizontal (exceto tabelas de dados).
- Nunca bloquear zoom (`user-scalable=no`).

### 16.8 Movimento

- Respeitar `prefers-reduced-motion: reduce`: desativar transições não essenciais e a rotação automática do Mural, deixando a navegação manual.

---

## 17. Microinterações

### 17.1 Tempos e curva

| Token | Duração | Uso |
|---|---|---|
| `dur-rapida` | 120ms | Cor de hover, borda, fundo |
| `dur-media` | 200ms | Dropdown, recolher/expandir, seta do atalho, toast |
| `dur-lenta` | 300ms | Modal e offcanvas (padrão do React Bootstrap) |

Curva: `cubic-bezier(0.2, 0, 0, 1)` (saída suave). Nada acima de 300ms em interface de trabalho.

### 17.2 Padrões

| Interação | Comportamento |
|---|---|
| Hover em botão | Muda só a cor de fundo (5.6). Sem crescer, sem sombra, sem deslocar |
| Hover em atalho / card clicável | Fundo `verde-50` + borda `verde-300`; a seta do atalho anda 2px |
| Hover em linha clicável | Fundo `verde-50`; cursor `pointer` |
| Foco | Contorno 2px aparece instantaneamente (sem transição) |
| Clique | Estado pressionado (`verde-800`) enquanto o botão é pressionado |
| Envio | Botão vira "Salvando…" com spinner em até 100ms; desabilitado até a resposta |
| Sucesso | Toast desliza de baixo (200ms); o registro novo ou alterado recebe fundo `verde-50`, que some em 2s |
| Erro | Alerta aparece sem animação de tremer; foco vai para o primeiro erro |
| Copiar código de acesso | O botão troca o rótulo para "Copiado" com ícone `check` por 2s; `aria-live` anuncia "Código copiado" |
| Auto-save | Texto "Salvando…" → "Salvo às HH:MM", sem spinner grande |
| Expandir / recolher | Altura com `dur-media`; ícone `chevron-down` gira 180° |
| Carregamento de lista | Esqueleto com pulsação suave (padrão do `Placeholder` com `animation="glow"`) |

### 17.3 Proibido

Animações de entrada em cascata em listas, parallax, efeitos de mola ou "bounce", confete, contadores animados de números, cards que "levantam" no hover, transições de página com deslizamento e animações em loop fora dos estados de carregamento e do Mural.

---

## 18. Implementação com React Bootstrap

*(Orientação para as próximas etapas. Nada disso foi aplicado ainda.)*

### 18.1 Arquivos previstos

```
frontend/src/
├─ styles/
│  ├─ tokens.css        ← variáveis --sg-* (cores, espaços, raios, sombras, fontes)
│  ├─ bootstrap-tema.css← sobrescrita das variáveis --bs-* e das classes .btn-*, .form-control:focus…
│  └─ sigot.css         ← classes próprias com prefixo sg- (layout, atalho, status, estado vazio…)
├─ components/
│  ├─ layout/  PortalLayout.tsx · PublicLayout.tsx · AuthLayout.tsx · CabecalhoPortal.tsx · MenuPrincipal.tsx · Rodape.tsx
│  └─ ui/      CabecalhoPagina.tsx · StatusBadge.tsx · EstadoVazio.tsx · EsqueletoTabela.tsx · BarraFiltros.tsx
│              Atalho.tsx · Painel.tsx · ConfirmacaoModal.tsx · Icone.tsx · ToastProvider.tsx · CampoInfo.tsx
```

Importação em `main.tsx`, **depois** do Bootstrap:

```ts
import 'bootstrap/dist/css/bootstrap.min.css';
import './styles/tokens.css';
import './styles/bootstrap-tema.css';
import './styles/sigot.css';
```

`index.css` e `App.css` (sobras do Vite) devem ser removidos na mesma etapa, porque usam outra paleta e não estão em uso. O `index.html` passa a ter `lang="pt-BR"` e o título "SIGOT".

### 18.2 Tokens (`tokens.css`)

```css
:root {
  /* Verde SIGOT */
  --sg-verde-950: #062414;  --sg-verde-900: #0A3520;  --sg-verde-800: #004A22;
  --sg-verde-700: #005828;  --sg-verde-600: #006931;  --sg-verde-500: #038E33;
  --sg-verde-400: #00A400;
  --sg-verde-300: #8CC3A9;  --sg-verde-200: #C4E1D3;  --sg-verde-100: #E3F1EA;
  --sg-verde-50:  #F1F9F3;  --sg-verde-claro-escuro: #BFE5CB;

  /* Ocre */
  --sg-ocre-700: #8A5A12;   --sg-ocre-600: #B7791F;   --sg-ocre-100: #F8EEDC;

  /* Neutros */
  --sg-cinza-950: #1C2321;  --sg-cinza-700: #4A5551;  --sg-cinza-600: #636D69;
  --sg-cinza-500: #8A9590;  --sg-cinza-300: #C9D1CD;  --sg-cinza-200: #DDE3E0;
  --sg-cinza-150: #E7ECE9;  --sg-cinza-100: #EEF2F0;  --sg-cinza-50:  #F5F7F6;
  --sg-branco: #FFFFFF;

  /* Semânticas: texto/sólido · fundo · borda */
  --sg-sucesso: #1E7A46;  --sg-sucesso-fundo: #E7F4EC;  --sg-sucesso-borda: #A8D5B9;
  --sg-aviso:   #7A4F00;  --sg-aviso-marca: #D99A00;    --sg-aviso-fundo: #FFF5DB;  --sg-aviso-borda: #F0D48A;
  --sg-erro:    #B42318;  --sg-erro-fundo: #FDECEA;     --sg-erro-borda: #F1B5AE;
  --sg-info:    #1F5F7A;  --sg-info-fundo: #E7F1F5;     --sg-info-borda: #A9CAD8;

  /* Tipografia */
  --sg-font-serif: 'Source Serif 4', Georgia, 'Times New Roman', serif;
  --sg-font-sans:  'Source Sans 3', 'Segoe UI', system-ui, -apple-system, Roboto, sans-serif;
  --sg-font-mono:  ui-monospace, Consolas, 'Cascadia Mono', monospace;

  /* Forma */
  --sg-raio-sm: 4px;  --sg-raio-md: 6px;  --sg-raio-lg: 8px;
  --sg-sombra-1: 0 4px 12px rgba(16, 35, 28, 0.08);
  --sg-sombra-2: 0 16px 40px rgba(16, 35, 28, 0.16);
  --sg-largura-padrao: 1200px;  --sg-largura-form: 800px;  --sg-largura-leitura: 720px;

  /* Movimento */
  --sg-dur-rapida: 120ms;  --sg-dur-media: 200ms;  --sg-curva: cubic-bezier(0.2, 0, 0, 1);
}
```

### 18.3 Tema do Bootstrap (`bootstrap-tema.css`)

O Bootstrap 5.3 lê variáveis CSS globais, mas os botões e o foco dos campos têm valores **compilados** por classe, então é preciso sobrescrever nos dois níveis:

```css
:root {
  --bs-primary: var(--sg-verde-600);          --bs-primary-rgb: 0, 105, 49;
  --bs-body-bg: var(--sg-cinza-50);           --bs-body-color: var(--sg-cinza-950);
  --bs-body-font-family: var(--sg-font-sans); --bs-secondary-color: var(--sg-cinza-700);
  --bs-border-color: var(--sg-cinza-200);     --bs-border-radius: var(--sg-raio-md);
  --bs-border-radius-lg: var(--sg-raio-lg);
  --bs-link-color: var(--sg-verde-600);       --bs-link-color-rgb: 0, 105, 49;
  --bs-link-hover-color: var(--sg-verde-700); --bs-link-hover-color-rgb: 0, 88, 40;
  --bs-focus-ring-color: rgba(0, 105, 49, 0.25);
}

.btn-primary {
  --bs-btn-bg: var(--sg-verde-600);            --bs-btn-border-color: var(--sg-verde-600);
  --bs-btn-hover-bg: var(--sg-verde-700);      --bs-btn-hover-border-color: var(--sg-verde-700);
  --bs-btn-active-bg: var(--sg-verde-800);     --bs-btn-active-border-color: var(--sg-verde-800);
  --bs-btn-disabled-bg: var(--sg-verde-600);   --bs-btn-disabled-border-color: var(--sg-verde-600);
  --bs-btn-focus-shadow-rgb: 0, 105, 49;
}

.form-control:focus, .form-select:focus {
  border-color: var(--sg-verde-600);
  box-shadow: 0 0 0 3px rgba(0, 105, 49, 0.25);
}

:focus-visible { outline: 2px solid var(--sg-verde-600); outline-offset: 2px; }
```

O mesmo vale para `.btn-outline-secondary`, `.btn-outline-primary`, `.btn-outline-danger`, `.form-check-input:checked`, `.pagination` (`--bs-pagination-active-bg`), `.nav-link` e `.dropdown-item`. **Nada de Sass**: o projeto usa o CSS compilado, e trocar isso exigiria uma dependência.

### 18.4 Convenções de código de interface

- Classes próprias usam o prefixo **`sg-`** (`sg-atalho`, `sg-status`, `sg-painel`), para nunca colidir com o Bootstrap.
- **Sem `style={{...}}` para cores, espaços e larguras.** Use token, classe utilitária do Bootstrap ou classe `sg-`. Inline só para valores calculados em tempo de execução (largura da barra do gráfico, tamanho em `vw` do Mural).
- Mapas de status ficam em **um único lugar** (ex.: `components/ui/StatusBadge.tsx`), e não em cada página.
- Mensagens continuam em `messages.ts` e nos UCs; o design system não cria textos de regra.
- Utilitários do Bootstrap permitidos para espaço: `m*-0…5`, `p*-0…5`, `gap-*`, conforme a escala da seção 7.1.

---

## 19. Exemplos práticos

### 19.1 Cabeçalho de página

```tsx
<CabecalhoPagina
  trilha={[{ rotulo: 'Início', para: '/' }, { rotulo: 'Turmas' }]}
  titulo="Turmas"
  descricao="Turmas de TCC sob sua responsabilidade."
  acoes={<Button onClick={abrirNova}><Icone nome="plus-lg" /> Nova turma</Button>}
/>
```

### 19.2 Listagem padrão (ex.: Turmas)

```
H1 Turmas                                                      [+ Nova turma]
Turmas de TCC sob sua responsabilidade.

┌ painel ────────────────────────────────────────────────────────────────────┐
│ ░ Ano letivo [2026]  Período [Todos▾]  Curso [Todos▾]  Nível [Todos▾]       │
│ ░                                                   [Pesquisar]  Limpar    │
│ 4 turmas encontradas                                                       │
│ Turma        Ano/Período  Curso  Nível  Responsável    Alunos  Código      │
│ ─────────────────────────────────────────────────────────────────────────  │
│ ECP-TCC1-A   2026/1       ECP    TCC1   Maria Souza        18  ABCD-1234 ⧉ │
│                                                     Alunos  TCCs  ⋮        │
│ ─────────────────────────────────────────────────────────────────────────  │
│ Mostrando 1–4 de 4                                                         │
└────────────────────────────────────────────────────────────────────────────┘
```

Mudanças em relação ao código atual: filtros e tabela no mesmo painel; "Nova Turma" primário (e não `success`); sem botão "Voltar"; ações extras ("Editar", "Assiduidade", "Inativar") no menu ⋮; código de acesso em fonte mono com botão de copiar.

### 19.3 Status

```tsx
<StatusBadge dominio="banca" valor={b.status_banca} />      // ● Agendada (info)
<StatusBadge dominio="resultado" valor={b.ind_resultado} /> // ● Aprovado com ressalvas (aviso)
```

### 19.4 Estado vazio

```tsx
<EstadoVazio
  icone="people"
  titulo="Nenhuma turma encontrada"
  texto={MSG.matricula.nenhumaMatricula}           // texto do UC, sem reescrever
  acao={<Button onClick={() => setMostrarModal(true)}>Entrar em uma turma</Button>}
/>
```

### 19.5 Confirmação destrutiva

```
┌ Inativar a turma ECP-TCC1-A? ─────────────────────── × ┐
│                                                        │
│ A turma deixa de aparecer nas listagens e os alunos    │
│ não poderão mais se inscrever.                         │
│                                                        │
├────────────────────────────────────────────────────────┤
│                         [Cancelar]  [Inativar turma]   │ ← perigo
└────────────────────────────────────────────────────────┘
```

(O texto da consequência e as mensagens M04/M07 vêm do UC_001.)

### 19.6 Início do aluno (notebook, 2 colunas)

```
Olá, Ana                                         ┏ (AL) ANA LIMA ━━━━━━━━━ ◺◸◺ ┓
Segunda-feira, 23 de novembro                    ┃ Aluno                        ┃ ← verde-900
                                                 ┃ Matrícula 2021000123         ┃
ACESSO RÁPIDO                                    ┃ Curso ECP · EST              ┃
┌──────────┐ ┌──────────┐ ┌──────────┐           ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
│ [■]      │ │ [■]      │ │ [■]      │           AGENDA          ‹ Hoje ›
│ Meu TCC  │ │Orientado-│ │ Bancas   │           D  S  T  Q  Q  S  S
│          │ │res       │ │          │              [23]    •
└──────────┘ └──────────┘ └──────────┘           qua., 03/12 · 14:00
┌──────────┐ ┌──────────┐                        Minha banca · Sala 12
│ [■]      │ │ [■]      │                        ● Agendada
│ Mural    │ │ Entrar em│
│          │ │uma turma │
└──────────┘ └──────────┘

Minhas turmas                                   [Entrar em uma turma]
┌──────────────────────┐ ┌──────────────────────┐
│ ECP-TCC2-A           │ │ ECP-TCC1-B           │
│ 2026/2 · TCC2 · ECP  │ │ 2026/1 · TCC1 · ECP  │
└──────────────────────┘ └──────────────────────┘
```

(Dados fictícios apenas para ilustrar o leiaute.)

### 19.7 Formulário em modal

```
┌ Nova turma ──────────────────────────────────────── × ┐
│ Campos com * são obrigatórios.                         │
│                                                        │
│ Código da turma *                                      │
│ [____________]                                         │
│ Ano letivo *          Período *                        │
│ [2026]                [1º semestre ▾]                  │
│ Curso *                                                │
│ [Selecione… ▾]                                         │
│ ⓧ Já existe uma turma com este código.  ← erro do UC   │
├────────────────────────────────────────────────────────┤
│                              [Cancelar]  [Salvar]      │
└────────────────────────────────────────────────────────┘
```

---

## 20. Restrições e checklist

### 20.1 Restrições visuais

- Sem gradientes (única exceção: o véu da foto do login).
- Sem sombra em cards e painéis.
- Sem card dentro de card ou painel dentro de painel.
- Sem cores fora da paleta. Hex novo só depois de entrar na seção 5.
- Sem cores por perfil.
- Sem `success`, `info`, `warning`, `light` ou `dark` em botões.
- Sem emoji ou símbolo Unicode como ícone.
- Sem mais de um badge de status por item.
- Sem texto em maiúsculas (exceto overline e siglas).
- Sem raio maior que 8px no portal.
- Sem fotografia nas páginas internas.
- Sem dado inventado: só aparece o que a API devolve.
- Sem trocar mensagens dos UCs.
- Sem novas dependências sem autorização (fontes e ícones incluídos).
- Sem Tailwind, shadcn/ui ou outro framework CSS.

### 20.2 Checklist para cada tela nova ou reformulada

- [ ] Usa o layout correto (Portal, Public, Auth) e não desenha cabeçalho/menu próprio.
- [ ] Tem um único H1 em serifa, com descrição opcional, e breadcrumb se for de segundo nível.
- [ ] No máximo uma ação primária por região; nenhum botão "Voltar" solto.
- [ ] Largura correta (1200 / 800 / 720px) e margens da seção 7.5.
- [ ] Conteúdo em painéis; cards só nos casos da seção 12.5.
- [ ] Cores somente de tokens; status pelo `StatusBadge` com o mapeamento oficial.
- [ ] Estados de carregamento (esqueleto), vazio, erro e sucesso (toast) tratados.
- [ ] Mensagens iguais às dos UCs.
- [ ] Labels visíveis, obrigatórios marcados, erros ligados aos campos.
- [ ] Navegável por teclado, com foco visível, e ícones com `aria-hidden` ou `aria-label`.
- [ ] Testada em 375px, 768px, 1280px e 1440px; tabela de registros vira lista no celular.
- [ ] Sem `style={{}}` para cor, espaço ou largura.
- [ ] Nenhuma regra de negócio, rota, permissão ou chamada de API alterada por causa do visual.

---

## 21. Plano de adoção

Ordem sugerida para as próximas tarefas (cada uma é uma etapa separada, sem mudar funcionalidades):

1. **Fundação:** `tokens.css`, `bootstrap-tema.css`, `sigot.css`; remover `index.css`/`App.css` do Vite; `index.html` com `lang="pt-BR"`, título e favicon. *Resultado: todo o sistema já fica verde, sem tocar nas páginas.*
2. **Ícones:** decidir entre o componente local `Icone.tsx` e o pacote `bootstrap-icons`.
3. **Layouts:** `PortalLayout` (cabeçalho, menu por perfil, rodapé) envolvendo as rotas protegidas em `AppRoutes.tsx` — **mesmos caminhos e mesmas proteções**; `PublicLayout` para planilha e verificação.
4. **Componentes base:** `CabecalhoPagina`, `Painel`, `StatusBadge`, `EstadoVazio`, `EsqueletoTabela`, `BarraFiltros`, `ConfirmacaoModal`, `ToastProvider`.
5. **Login e cadastro** (AuthLayout) com as fotos da fauna (`assets/login/`) e a logo (`assets/marca/`), depois de registrar origem e autor das fotos.
6. **Início por perfil.**
7. **Páginas de listagem:** Turmas, TCCs da turma, Alunos da turma, Bancas, Instrumentos.
8. **Páginas de detalhe e formulários:** Meu TCC, ficha do TCC, Perfil docente, Integrações, Publicar no mural.
9. **Dashboard, Match, Moderação e Mural** (tokens no tema escuro).
10. **Revisão de acessibilidade** com teclado e leitor de tela.

Em cada etapa: `npm run build` sem erros, conferência visual nas quatro larguras e checklist da seção 20.2.
