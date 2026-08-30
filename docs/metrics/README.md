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
