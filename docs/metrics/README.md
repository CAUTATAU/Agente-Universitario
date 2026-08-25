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

## Prompt caching — medido em produção (Bedrock, 2026-08-24)

Resultado de `scripts/smoke_test.py`, duas chamadas com prefixo idêntico por modelo:

| Modelo | Input sem cache | Input com cache | Lido do cache | Veredito |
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

Não vale inflar o prompt para cruzar o piso do Haiku: o objetivo do roteamento é justamente
mandar as consultas simples para o modelo barato, e pagar 2048 tokens de prefixo para
economizar 90% deles sai pior que pagar 1438 sem cache.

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
