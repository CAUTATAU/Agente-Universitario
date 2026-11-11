# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## O que é

Agente conversacional que responde dúvidas acadêmicas de alunos da Unifor (notas, horários,
disciplinas, mensalidades, histórico). É uma API FastAPI que embrulha um agente do
**Strands SDK** rodando sobre modelos Claude no **Amazon Bedrock**. Projeto final de curso
(PF2) — o backlog está organizado em sprints com IDs de task (CUS-03, DAD-02, SEG-05…) que
aparecem nas mensagens de commit.

## Comandos

```bash
.venv\Scripts\python.exe -m pytest test/ -v
```

Um teste específico:

```bash
.venv\Scripts\python.exe -m pytest test/test_academic_rules.py::test_media_parcial -v
```

Subir a API localmente:

```bash
.venv\Scripts\uvicorn.exe app.main:app --reload --port 8080
```

Medir o custo em tokens do prefixo fixo (system prompt + tool specs) enviado a cada requisição:

```bash
.venv\Scripts\python.exe scripts\token_report.py
```

Métricas de qualidade (latência, isolamento e acerto contra gabarito) sobre traces já gravados
no Langfuse, sem rodar o agente. O gabarito tem dados de alunos reais e fica fora do git
(`docs/metrics/gabarito-*.csv`); com `--enviar-scores` o acerto vira score em cada trace:

```bash
.venv\Scripts\python.exe scripts\metricas_traces.py --de 2026-10-01 --ate 2026-11-01 --gabarito docs\metrics\gabarito-outubro.csv
```

Dependências de desenvolvimento (inclui pytest) ficam em `requirements-dev.txt`; as de
produção em `requirements.txt`, com versões pinadas.

Rode sempre a partir da raiz do repositório: `app/` é um namespace package (sem `__init__.py`)
e os imports são absolutos (`from app.tools...`). Não há linter configurado.

## Arquitetura

O fluxo de uma pergunta atravessa quatro camadas, e a fronteira entre elas é o que importa:

```
POST /chat  →  session_registry  →  Agent (Strands)  →  tool  →  adapter  →  API do aluno
                                                                    ↓
                                                          academic_rules (cálculos)
```

- **`app/tools/*_tool.py`** — só declara a interface que o LLM enxerga (nome + description) e
  delega. Toda description entra no prompt de **toda** requisição, então é superfície de custo.
- **`app/adapters/*_adapter.py`** — HTTP contra a API de dados do aluno (`BASE_URL_API`,
  rotas `aluno/*` e `financeiro/*`), filtra a resposta e **anexa os campos calculados**.
  Todos devolvem `{"success", "message", "result"}` (mesmo tipo no sucesso e no erro),
  usam `timeout=30` e capturam `RequestException` em vez de propagar.
- **`app/adapters/api_erros.py`** — lê o envelope de erro da API
  (`{"erro": {"codigo", "mensagem"}, "detail"}`, com fallback no `detail` do formato antigo).
  `mensagem_para_modelo(exc)` classifica a falha para o modelo responder o certo: sessão
  expirada pede relogin, timeout e 5xx pedem para tentar mais tarde, 404 nas rotas `unique`
  vira resposta vazia em vez de erro. Sem isso toda falha virava "problema temporário" e o
  aluno repetia uma ação que nunca funcionaria.
- **`app/services/academic_rules.py`** — funções puras com as regras da universidade
  (frequência mínima 75%, AV3 ≥ 4.0, média final ≥ 5.0, decodificação de horários tipo `M2AB`).
- **`app/agent/`** — factory do agente, registry de sessões, router de modelos e o
  conversation manager.
- **`app/observability.py`** — tracing no Langfuse. O Strands já emite spans `gen_ai.*` e o
  Langfuse v4 registra um span processor no TracerProvider **global**, então basta ligar o
  exportador — **nunca chame `StrandsTelemetry()`** junto, os dois brigariam pelo mesmo global.
  E `setup_langfuse()` tem de rodar **antes do primeiro `Agent`** (por isso está no `lifespan`):
  o Strands congela o provider num singleton na primeira construção, e inverter a ordem faz os
  traces sumirem sem erro. Detalhes em [docs/observabilidade.md](docs/observabilidade.md).

### Três invariantes que não são óbvias no código

**1. Cálculo é responsabilidade do código, nunca do prompt.** Médias, situação de aprovação,
nota necessária e conversão de horários são computados em `academic_rules.py` e anexados pelos
adapters; o system prompt apenas manda relatar os campos prontos. Colocar uma regra dessas no
prompt custa tokens em toda requisição e o modelo erra aritmética. Ao adicionar um cálculo novo,
ele vai para `academic_rules.py` com teste, não para o prompt. Quando a própria API já soma
(caso de `financeiro/resumo`, que devolve total pago/aberto/atrasado), use o campo pronto em vez
de mandar o modelo somar a lista.

**2. Tool nunca recebe `token` como parâmetro.** Parâmetros com default entram no JSON schema
enviado ao modelo — um JWT hardcoded como default já custou ~600 tokens por requisição aqui.
As tools declaram `agent=None`, que é um parâmetro *especial* do Strands: fica fora do schema e
é injetado na execução. O token sai de `resolve_token(agent)`
([token_provider.py](app/tools/token_provider.py)), que lê `agent.state["token"]` com fallback
na env `STUDENT_TOKEN`. A parte multiusuário já funciona (token da requisição vence a env), mas
**uma chamada sem token responde com os dados do aluno do `STUDENT_TOKEN`** — em produção isso é
vazamento, não autenticação frouxa. Isso e a expiração do JWT estão levantados, com evidência,
em [docs/seg-03-autenticacao.md](docs/seg-03-autenticacao.md) para a task SEG-03 (Sprint 3).

**3. O `BedrockModel` é compartilhado entre sessões de propósito; o resto é por sessão.**
Prefixo idêntico faz um aluno reaproveitar o cache criado por outro, então
`sonnet_model`/`haiku_model` são instâncias de módulo. Já o `conversation_manager` guarda o
resumo da conversa e **precisa** ser novo a cada `create_agent()` — compartilhá-lo misturaria
histórico entre alunos. Pelo mesmo motivo, nada volátil (timestamp por requisição, ID de usuário)
pode entrar no system prompt: invalida o cache de todo mundo.

Dado por aluno vai para as **mensagens**, que ficam depois do `cachePoint`. É o que
`_contexto_do_aluno` faz em [session_registry.py](app/agent/session_registry.py): lê nome e
curso do próprio JWT (`dados_do_token`) e semeia a conversa, para o agente cumprimentar pelo
nome. Custa ~43 tokens; mandar o modelo chamar `student_profile` na saudação custava +2446
(duas invocações, cada uma carregando o prefixo inteiro), e pôr o nome no system prompt
acabaria com o cache compartilhado. Se chegar token de outro `sub` na mesma sessão, o registry
recomeça do zero — senão o aluno novo herdaria histórico e nome do anterior.

### O contrato da API acadêmica tem duas pegadinhas

**`/aluno/disciplinas/{codigo}` devolve `DesempenhoOutput`, não `DisciplinaOutput`.** Apesar do
path, o cadastro da disciplina vem aninhado em `disciplina.*` (nome, professor, horário, carga
horária), e no topo ficam só as notas. Ler os campos no nível errado não dá erro — devolve tudo
`null` em silêncio, e o modelo responde que não sabe. Foi assim que a tool
`student_disciplines_unique` ficou quebrada em produção sem ninguém notar.

**As chaves de código mudam por rota:** `/aluno/disciplinas` usa `codDisciplina` + `nome`;
`/aluno/horarios` e `/aluno/calendario-avaliacoes` usam `codigo` + `disciplina` (que aí é o nome,
não um objeto). É intencional do lado da API.

Por isso existe [test/test_adapters_contract.py](test/test_adapters_contract.py), com fixtures
literais dos schemas: sem ele, mudança de shape falha em runtime sem quebrar teste nenhum.
Ao mexer em adapter, atualize a fixture junto.

### Eficiência de custo

A Sprint 1 foi inteira sobre isso, e as decisões continuam valendo: prompt caching
(`cache_prompt`/`cache_tools` no `BedrockModel`), janela de histórico que sumariza
proativamente acima de `WINDOW_MAX_MESSAGES`
([windowed_summarizing_manager.py](app/agent/windowed_summarizing_manager.py) — o
`SummarizingConversationManager` do Strands sozinho só age em estouro de contexto), e
roteamento por heurística regex entre Haiku (consultas factuais) e Sonnet (análise) em
[model_router.py](app/agent/model_router.py).

Antes e depois de mexer em prompt ou tool descriptions, rode `scripts/token_report.py` e
compare com `docs/metrics/`. Trate o número dele como comparativo, não absoluto: ele estima
por caracteres e já subestimou o real entre 26% e 52%.

O Bedrock exige prefixo mínimo para cachear — ~1024 tokens no Sonnet, ~2048 no Haiku — e esse
piso vale sobre o **bloco do `cachePoint`** (system + tools), não sobre o `inputTokens` total
da requisição. Medir o total já levou a subestimar o gap aqui. O número certo vem do próprio
Bedrock, em `cacheWriteInputTokens`/`cacheReadInputTokens`: hoje **1950 tokens**, então cacheia
no Sonnet e não no Haiku. Quando o mínimo não é atingido o `cachePoint` é ignorado em silêncio,
então `cacheReadInputTokens` zerado no Haiku não é bug.

Cuidado ao ler custo no log: `accumulated_usage` do Strands soma a **vida inteira do agente**
(a sessão toda). O `/chat` loga o custo da pergunta em `in=` e o acumulado em `sessao_total_in=`.
E a janela de histórico não é alavanca de economia: sumarizar custa uma chamada ao modelo, então
janela menor saiu **mais cara** na medição — ela é teto de segurança, deve disparar raro e cortar
fundo. Ambos com números em `docs/metrics/README.md`.

## Ambiente e AWS

Variáveis em `.envexample`. `BASE_URL_API` aponta para a API de dados do aluno (outro
repositório, mantido por outra pessoa da equipe); `KNOWLEDGE_BASE_ID` é a Knowledge Base do
Bedrock usada por `knowledge_base_query`.

Model access no Bedrock é por conta e muda: o Sonnet 4 que o projeto usava virou **legacy** e
passou a recusar chamadas. `list-inference-profiles` mostra o que existe na região, não o que
a conta pode chamar — para saber, tente um `converse` de verdade (receita em `docs/metrics/`).

### Ambiente atual (conta 977055027773, us-east-1)

O AWS CLI usa o profile `default` (o antigo `moemia` deixou de existir). A infra do agente
convive com a da API acadêmica, mantida por outra pessoa da equipe:

| Recurso | Valor |
|---|---|
| Cluster ECS | `agente-academico-cluster` (compartilhado) |
| Serviço / task family | `agente-strands-service` / `agente-strands` |
| ECR | `agente-strands` (lifecycle: só as 3 últimas imagens) |
| Logs | `/ecs/agente-strands` (retenção 7 dias) |
| Capacidade | **Fargate Spot**, 256 CPU / 512 MB |
| ALB | `agente-academico-alb`, listener HTTP:80 — regra `path=/chat` → agente; default → API acadêmica |

O agente **não recebe mais AWS keys**: a `agente-strands-task-role` dá o acesso ao Bedrock e o
boto3 pega a credencial da task sozinho. `STUDENT_TOKEN` vem do SSM Parameter Store
(`/agente-strands/student-token`), que é gratuito — Secrets Manager cobraria por segredo.

Duas armadilhas do ambiente: o ALB **só tem listener HTTP na 80**, então `https://` na URL dá
timeout (o security group descarta o pacote em silêncio, por isso não vem "connection refused");
e no Git Bash é preciso prefixar `MSYS_NO_PATHCONV=1` em comandos com ARNs ou paths tipo
`/ecs/...`, senão o MSYS os converte em caminho Windows.

## Convenções

- Trabalho vai para a branch `dev`; `main` é a de release (e é o gatilho do workflow de deploy).
- Um commit por task da sprint, com o ID no final da mensagem:
  `added exam date tool #15`, `isolated per-user sessions with in-memory registry CUS-06`.
- Código e comentários em português quando explicam domínio acadêmico; nomes de tools e suas
  descriptions em inglês (são lidos pelo modelo).
- Testes em `test/`, nomeados `test_*.py` — o pytest não coleta arquivos fora desse padrão.
