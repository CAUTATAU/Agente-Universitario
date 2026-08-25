# Métricas da Sprint 1 — Eficiência de custos

Medições do prefixo fixo (system prompt + tool specs) enviado ao modelo em **toda**
requisição. Gerado por `scripts/token_report.py`.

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

Além da redução do prefixo, a sprint entregou três alavancas cujo efeito só é
mensurável em produção:

- **Prompt caching** (`cache_prompt`/`cache_tools`): leitura de cache custa ~10% do
  preço do token de entrada.
- **Janela de histórico com sumarização**: o histórico para de crescer sem limite.
- **Roteamento Haiku/Sonnet**: consultas factuais custam ~1/3 do input do Sonnet.

## Pendente de validação em produção

O smoke test contra o Bedrock não pôde ser executado: a conta AWS (977055027773)
está em processo de verificação pela Amazon. Quando liberar, rodar o passo 3 da
seção "Verificação end-to-end" do plano da sprint e registrar aqui os valores reais
de `cacheReadInputTokens`.

**Atenção ao limite mínimo de cache:** o Bedrock só cacheia prefixos acima de ~1024
tokens (Sonnet). Com o prefixo em ~946 tokens estimados, o caching pode não ativar —
o Bedrock ignora o `cachePoint` silenciosamente, sem erro. Se o log de produção
mostrar `cacheReadInputTokens` sempre zero, a decisão é entre aceitar (a dieta
sozinha já entrega −80%, bem acima da meta de −40% da sprint) ou reintroduzir
conteúdo útil e estável ao prompt para cruzar o limite.
