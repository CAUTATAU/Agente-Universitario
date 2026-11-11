# Métricas da Sprint 1 — Eficiência de custos

## Prefixo fixo (system prompt + tool specs)

Enviado ao modelo em **toda** requisição. Estimativa por caracteres, gerada por
`scripts/token_report.py`:

| Momento | System prompt | Tool specs | Prefixo fixo total |
|---|---|---|---|
| Antes (commit `a50cc79`) | ~1124 tokens | ~3580 tokens (12 tools) | **~4704 tokens** |
| Depois (Sprint 1) | ~276 tokens | ~670 tokens (11 tools) | **~946 tokens** |
| Redução | −75% | −81% | **−80%** |

De onde veio a economia:

- Remoção da tool `calculator`, cujo schema sozinho custava ~1861 tokens por requisição.
- Remoção do JWT hardcoded como default nas tools: o token entrava no JSON schema
  de 10 tools em toda requisição.
- Regras de cálculo de média e a tabela de conversão de horários saíram do prompt
  para `app/services/academic_rules.py`.

> **Cuidado com os números acima.** `token_report.py` estima dividindo caracteres por 3.5.
> Medido contra o Bedrock, o prefixo real é **1438 tokens**, ~52% acima da estimativa —
> português acentuado gasta mais tokens do que a heurística sugere. Use o script para
> comparar antes/depois, não como valor absoluto.

## Prompt caching — medido contra o Bedrock

Resultado de `scripts/smoke_test.py`, duas chamadas com prefixo idêntico por modelo.

Medição de 30/08/2026, **após** reescrever as tool descriptions para desambiguar a escolha
de tool (prefixo cresceu de 1438 para 1942 tokens reais):

| Modelo | Input sem cache | Input cobrado | Lido do cache | Veredito |
|---|---|---|---|---|
| Sonnet 4.6 | 1942 | **337** | 1606 | Cache ativo |
| Haiku 4.5 | 1942 | 1942 | 0 | Sem cache — faltam 106 tokens para o piso |

Medição anterior, logo após a Sprint 1:

| Modelo | Input sem cache | Input cobrado | Lido do cache | Veredito |
|---|---|---|---|---|
| Sonnet 4.6 | 1438 | **337** | 1102 | Cache ativo |
| Haiku 4.5 | 1438 | 1438 | 0 | Sem cache |

O Bedrock exige um prefixo mínimo para cachear: **~1024 tokens no Sonnet, ~2048 no Haiku**.
Com 1438 tokens o prefixo cruza o piso do Sonnet mas não o do Haiku — por isso o mesmo
código cacheia em um modelo e não no outro. Quando o mínimo não é atingido, o Bedrock
ignora o `cachePoint` silenciosamente, sem erro: `cacheReadInputTokens` zerado no Haiku
**não é bug de código**.

Efeito combinado no Sonnet: dos 4704 tokens originais, restam 337 cobrados a preço cheio
mais 1102 a ~10% do preço.

Sobre cruzar o piso do Haiku: quando o prefixo era 1438 faltavam 610 tokens (42% de inflação
artificial) e não compensava. Com 1942 faltam apenas 106 (~5%), e a conta inverteu — 1942
tokens a preço cheio contra ~205 de leitura de cache é ~89% de economia nas consultas
factuais, que são a maioria. A ressalva é o TTL de 5 minutos e a escrita a 125%: com tráfego
esparso paga-se o ágio sem colher leituras. Numa conversa de WhatsApp, com várias mensagens
seguidas, compensa da segunda em diante. Se for fazer, use conteúdo útil (formatação de
valores e datas, fallback quando a KB não retorna nada) em vez de texto morto.

> **O `token_report.py` subestima em proporção variável** — 52% numa medição, 26% em outra.
> Nunca decida sobre o piso de cache pela estimativa; meça com o `smoke_test.py`.

## Modelos

`us.anthropic.claude-sonnet-4-20250514-v1:0` (usado até a Sprint 1) foi marcado como
**legacy** pela AWS e recusa chamadas de contas que não o usavam nos últimos 30 dias.
O modelo complexo passou para `us.anthropic.claude-sonnet-4-6`. `claude-sonnet-5` e
`claude-opus-5` aparecem em `list-inference-profiles` mas não estão liberados para a
conta 977055027773.

Para checar o que a conta pode usar de fato, `list-inference-profiles` não basta — é
preciso tentar uma chamada real:

```bash
aws bedrock-runtime converse --model-id <id> --messages '[{"role":"user","content":[{"text":"ok"}]}]' --region us-east-1 --profile moemia
```

## Verificação

`scripts/smoke_test.py` cobre as três alavancas de custo contra o Bedrock real (caching,
roteamento e isolamento de sessões). Os testes unitários (`pytest test/`) cobrem a lógica
sem precisar de AWS.

## Janela de histórico — medido em 30/08/2026

Sequência fixa de 8 perguntas na mesma sessão, Haiku, medindo o custo **por pergunta**
(a diferença do `accumulated_usage`, não o acumulado):

| Configuração | Média por pergunta | Sumarizações |
|---|---|---|
| janela 40 / preserva 10 | **4.958** | 0 |
| janela 16 / preserva 4 / ratio 0.6 | 5.622 | 2 |
| janela 12 / preserva 10 | 6.035 | 5 |

Baixar a janela **encarece**. Sumarizar é uma chamada extra ao modelo: com `preserve_recent=10`
contra uma janela de 12, ela remove só 2-3 mensagens por vez e paga uma chamada inteira por isso.

A janela não é alavanca de economia — é teto de segurança contra conversas muito longas
estourarem contexto e custo. Deve disparar **raro** e cortar **fundo**: por isso a config é
`max_messages=40`, `preserve_recent_messages=6`, `summary_ratio=0.5`.

> **`accumulated_usage` soma a vida inteira do agente**, ou seja, a sessão toda
> (`event_loop_metrics` é criado uma vez no `Agent.__init__` e `update_usage` faz `+=`).
> O custo de uma pergunta é a diferença antes/depois — é o que o log do `/chat` mostra
> em `in=`, com o acumulado em `sessao_total_in=`.

### Onde os tokens de uma pergunta realmente vão

Medido contra o Bedrock com a mensagem "opa":

| Componente | Tokens |
|---|---|
| a mensagem do aluno | 9 (0,5%) |
| system prompt | 393 |
| tool specs (11 tools) | 1528 |

Custo marginal por tool: ativar tool use + a 1ª tool custa **652 tokens**; cada tool adicional
custa só **75 a 107**. Remover uma tool economiza quase nada — não adianta caçar tool para cortar.

## Como medir o prefixo cacheável (e o erro que cometemos)

O Bedrock **não** avalia o total de `inputTokens` contra o piso de cache — ele avalia só o
bloco coberto pelo `cachePoint`, que é system prompt + tool specs. A mensagem do aluno e o
histórico ficam de fora.

Medir o total leva a subestimar o gap. Aconteceu aqui: `inputTokens` de ~1930 contra o piso de
2048 sugeria faltar 118 tokens, quando na verdade faltavam **311**.

A medida correta vem do próprio Bedrock, no campo `cacheWriteInputTokens` (primeira chamada)
ou `cacheReadInputTokens` (chamadas seguintes) de um modelo que **já cacheia** — no nosso caso
o Sonnet. Prova de que esse número é só o prefixo: ele não muda com o tamanho da mensagem.

```
msg de   2 chars -> input=325  cache_read=1737
msg de 300 chars -> input=524  cache_read=1737   <- prefixo constante
```

Prefixo cacheável atual: **1737 tokens**. Cacheia no Sonnet (piso ~1024), não no Haiku
(piso ~2048). Decisão de 30/08/2026: não inflar o prompt em ~18% com conteúdo escrito só para
cruzar o limiar — o ganho seria de US$1,50 a US$4,50/mês, abaixo do custo da própria infra.

## Qualidade — traces de produção de outubro (ENT-02)

Medido em 11/11/2026 sobre os traces de 19 a 22/10/2026 no Langfuse: **99 conversas de 14
alunos**, quase todas no Haiku 4.5 (145 de 147 chamadas ao modelo). O serviço estava desligado,
então nada foi reexecutado — as métricas saem do tráfego real, com `scripts/metricas_traces.py`.

### Latência (por conversa, da mensagem do aluno à resposta)

| | n | p50 | p95 | máx. |
|---|---|---|---|---|
| geral | 95 | 2,8 s | 5,0 s | 18,3 s |
| com tool | 45 | 3,9 s | 6,4 s | 18,3 s |
| sem tool | 50 | 1,7 s | 3,0 s | 4,1 s |

Quatro respostas vazias ficaram de fora: foram requisições cortadas quando o serviço foi
desligado, não latência do agente (chegavam a 18,8 s e inflavam o p95 das respostas sem tool
para 10,3 s). O máximo de 18,3 s foi uma consulta à base de conhecimento.

### Isolamento entre alunos

| Verificação | Resultado |
|---|---|
| alunos / sessões / conversas cobertas | 14 / 14 / 99 |
| sessões com mais de um aluno | 0 |
| alunos com mais de um nome no contexto | 0 |
| traces contendo o nome completo de outro aluno | 0 |

Passou. É evidência do uso real, não um teste adversarial — ninguém tentou ler os dados de
outro aluno. O caso conhecido de vazamento (requisição sem token cai no `STUDENT_TOKEN`) segue
em [seg-03-autenticacao.md](../seg-03-autenticacao.md).

### Taxa de acerto contra gabarito

| Recorte | certas / avaliáveis | taxa |
|---|---|---|
| **geral** | 69 / 93 | **74,2%** |
| sem mensagens sociais | 45 / 68 | 66,2% |
| dado pessoal (notas, faltas, horários, provas, mensalidades) | 36 / 54 | 66,7% |
| institucional (base de conhecimento) | 3 / 7 | 42,9% |
| fora de escopo | 6 / 7 | 85,7% |
| social (saudação, agradecimento) | 24 / 25 | 96,0% |

**Metodologia.** Cada mensagem foi corrigida contra os dados que as próprias tools devolveram
naquele trace (ou antes, na mesma sessão) e o gabarito foi revisado à mão. `parcial` conta como
erro; respostas vazias e casos sem como saber a verdade (6) saem do denominador. O gabarito tem
dados de alunos reais e não está no repositório — a cópia compartilhável é o score
`acerto_gabarito` gravado em cada trace no Langfuse, com o motivo do erro no comentário.

**Onde o agente erra** — quatro padrões respondem pela maior parte dos 24 erros:

1. **Contas feitas pelo modelo** — faltas que ainda pode ter, média de frequência por semestre,
   total de disciplinas aprovadas. Viola a invariante 1: o adapter de frequência entrega só o
   percentual e o `abaixo_do_minimo`, então o modelo calcula o resto (e errou a unidade das faltas).
2. **Datas relativas** — "amanhã", "vence hoje", "já venceu" errados em 4 respostas. A data
   estava **certa no prompt nas 99 conversas**; o erro é a aritmética de datas do modelo, não
   saber o dia.
3. **Horário do Centro de Convivência** — 3 de 3 vezes o agente atribuiu a ele o horário da
   Biblioteca, que chega no mesmo trecho da base de conhecimento (onde o Centro só diz
   "horário do campus").
4. **Listas incompletas** — provas e aulas omitidas ao listar datas ou o dia seguinte.
