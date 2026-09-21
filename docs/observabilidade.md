# Observabilidade — Langfuse v4

O log do `/chat` no CloudWatch responde *quanto custou*. O Langfuse responde *por que o
agente respondeu aquilo*: qual tool foi chamada, com que argumentos, o que a API devolveu
e onde o tempo foi gasto. Os dois bugs de contrato da sprint passada — campos chegando
`null` em silêncio — são exatamente a classe de problema que um trace expõe de imediato.

## Como funciona

```
Agent (Strands)  →  spans com atributos gen_ai.*  →  TracerProvider GLOBAL
                                                            ↓
                                     LangfuseSpanProcessor (registrado por get_client())
                                                            ↓
                              OTLP  →  https://us.cloud.langfuse.com/api/public/otel/v1/traces
```

Não há adaptador a escrever: o Strands instrumenta o event loop nativamente em
OpenTelemetry e o Langfuse v4 é OTel-nativo. O trabalho é ligar o exportador na ordem certa.

## Três coisas que quebram em silêncio

**1. Ordem de inicialização.** `strands/telemetry/tracer.py` mantém o tracer num singleton
preguiçoso que captura `trace_api.get_tracer_provider()` na construção. Esse singleton nasce
no **primeiro `Agent()`**. Se o Langfuse subir depois disso, ele registra o processor num
provider que o Strands já não usa — e os traces somem **sem erro nenhum**. Por isso
`setup_langfuse()` roda no `lifespan` do FastAPI, antes da primeira requisição.

**2. Nunca chamar `StrandsTelemetry()` junto.** Ela cria o próprio TracerProvider e o
registra como global. Com o Langfuse fazendo o mesmo, um dos dois é ignorado. Só o Langfuse
configura o provider aqui.

**3. Filtro de exportação.** O Langfuse só exporta spans que pareçam de LLM — na prática, os
que têm atributos `gen_ai.*`. Os do Strands têm (`gen_ai.system`, `gen_ai.operation.name`,
`gen_ai.tool.name`, `gen_ai.usage.*`), então passam. Se um dia spans próprios não aparecerem,
é o primeiro suspeito.

## Ambientes

Separados **apenas** pela variável `LANGFUSE_TRACING_ENVIRONMENT`. Ambientes não são criados
na interface — passam a existir quando o primeiro trace chega com aquele valor.

| Ambiente | Origem | Onde é definido |
|---|---|---|
| `dev` | sua máquina | `.env` |
| `prod` | ECS, via ALB | `task-definition.json` |

Ambos no mesmo projeto. Se um trace aparecer em `default`, a variável não chegou ao processo.
O valor deve casar com `^(?!langfuse)[a-z0-9-_]+$`, no máximo 40 caracteres.

## O que cada conversa carrega

Definido em `contexto_da_conversa` ([app/observability.py](../app/observability.py)) e
aplicado no `/chat`:

- **`session_id`** — o mesmo da requisição, que no WhatsApp será o telefone. Agrupa a conversa.
- **`user_id`** — o `sub` do JWT, ou seja, a matrícula. Não o nome: serve de chave de
  agrupamento sem repetir dado identificável que já vai no conteúdo.
- **tag de modelo** — `haiku` ou `sonnet`, conforme o roteador decidiu. Permite conferir na
  prática a proporção de roteamento da CUS-07.

## Hierarquia de um trace

Verificado contra o serviço real:

```
AGENT       invoke_agent Moemia
  SPAN      execute_event_loop_cycle
    GENERATION  chat                     (tokens, modelo, cache)
    TOOL        knowledge_base_query     (argumentos e retorno)
```

Os spans de `chat` trazem `gen_ai.usage.cache_read_input_tokens` e
`cache_write_input_tokens`, então o prompt caching aparece no painel sem trabalho extra —
dá para cruzar com o `in=` do log do `/chat`, que deve coincidir.

## Degradação graciosa

Sem `LANGFUSE_PUBLIC_KEY` e `LANGFUSE_SECRET_KEY` no ambiente, a aplicação sobe igual e
registra `langfuse: sem credenciais, tracing desativado`. Falha de autenticação, erro de
inicialização ou erro ao propagar atributos são todos capturados: **observabilidade nunca
derruba o agente**. É o que permite CI e desenvolvimento local rodarem sem Langfuse.

## Diagnóstico

Se nenhum trace aparecer, nesta ordem: (1) `setup_langfuse()` rodou depois do primeiro
`Agent`; (2) filtro de exportação; (3) faltou `flush()`. Para investigar,
`export LANGFUSE_DEBUG=True` e rodar de novo.

Para conferir por API em vez do painel — atenção, `GET /api/public/traces` foi
**descontinuado no v4** e responde `410 Gone`; o endpoint atual é:

```bash
curl -H "Authorization: Basic <base64 pk:sk>" \
  "https://us.cloud.langfuse.com/api/public/v2/observations?limit=25&fields=core,basic,usage"
```

## Decisão registrada sobre dados

Os traces vão **íntegros**, sem masking: nome do aluno, notas, frequência, situação de
reprovação e valores de mensalidade saem da AWS para o Langfuse Cloud (região US). Decisão
tomada em 21/09/2026 para o contexto acadêmico, com dados de teste.

Antes de qualquer uso com alunos reais isso deve ser reavaliado junto da SEG-03, que já trata
do manuseio de dados do aluno. O masking do Langfuse pode ser ligado depois sem refazer a
integração — é uma função de transformação na inicialização do cliente.

## Custo e desempenho

Plano gratuito do Langfuse cobre a escala atual. A exportação é HTTP assíncrona em lote, fora
do caminho da resposta ao aluno. Em Fargate Spot a interrupção dá 2 minutos de aviso e o
`flush()` no shutdown reduz a perda, mas spans em voo no instante da interrupção podem sumir —
aceitável para observabilidade.
