# Métricas de qualidade a partir dos traces de outubro — design

## Por quê

A meta da Sprint 1 era cortar custo "mantendo a qualidade das respostas". O relatório técnico
mediu o corte (84%), mas não a qualidade. O relatório de métricas da entrega precisa de três
números: taxa de acerto com gabarito, latência e isolamento entre alunos. O serviço está
desligado na AWS, então as métricas saem do que já foi registrado: os traces de produção de
outubro no Langfuse (99 conversas de 14 alunos reais, entre 19 e 22/10).

## Objetivos

- Taxa de acerto sobre as perguntas reais de outubro, com um gabarito revisado por uma pessoa.
- Latência p50/p95/máx por conversa, separada entre respostas com e sem tool.
- Isolamento verificado entre todos os alunos de outubro, não só entre dois.
- Um script que dá para rodar de novo sobre outro período, quando houver mais tráfego.

## Fora do escopo

- Rodar o agente de novo: o serviço está desligado e não há gabarito para perguntas novas.
- Teste de isolamento adversarial, em que um aluno tenta ver os dados de outro. Fica para a SEG-03.
- Avaliação automática por LLM.

## Restrições

- Os traces têm nomes, notas e mensalidades de alunos reais. O gabarito fica fora do git
  (`docs/metrics/gabarito-outubro.csv`, no `.gitignore`), e no `docs/metrics` só entram números
  agregados. A cópia compartilhável do gabarito são os scores gravados no Langfuse.
- O `run_batched_evaluation` do SDK lê pela API legada, que não funciona na plataforma v4, e o
  `GET /api/public/traces` responde 410. A leitura é feita pela `GET /api/public/v2/observations`.

## Abordagens consideradas

| Abordagem | Trade-off | Decisão |
|---|---|---|
| Gabarito rascunhado a partir dos dados das tools e revisado pelo Cauã | Mais fácil de defender na banca; dá trabalho de revisão uma vez | **Escolhida** |
| Juiz LLM no Bedrock comparando resposta com os dados das tools | Automático e repetível, mas é um LLM corrigindo outro | Descartada |
| Dataset + `run_experiment` com o agente rodando de novo | Comparação limpa entre rodadas, mas exige o serviço no ar | Inviável agora |

## Desenho

`scripts/metricas_traces.py --de 2026-10-01 --ate 2026-11-01 [--gabarito CSV] [--enviar-scores]`

1. Baixa todas as observações do período pela API v2 (paginando por cursor). Cada conversa é a
   observação raiz `invoke_agent Moemia`.
2. **Latência:** usa a `latency` da raiz. Calcula p50/p95/máx no geral, com tool e sem tool.
3. **Isolamento:** passa se as três condições valerem: (a) cada `session_id` tem um único `user_id`;
   (b) cada `user_id` tem um único nome no contexto da sessão; (c) nenhum trace contém o nome
   completo de outro aluno nas saídas. Imprime a contagem de alunos, sessões e conversas cobertas.
4. **Acerto:** lê o gabarito (`n, trace_id, categoria, tool_esperada, resposta_esperada,
   veredito, motivo`). Taxa = `certo` / avaliáveis, no geral e por categoria. `parcial` conta
   como erro, `sem_resposta` também, e `nao_avaliavel` sai do denominador.
   Com `--enviar-scores`, grava em cada trace um score `acerto_gabarito` (1/0) com o motivo no comentário.
5. Imprime as três tabelas em Markdown, para colar em `docs/metrics/README.md`.

As funções de cálculo (percentil, checagem de isolamento e taxa) são puras e ganham um teste em
`test/test_metricas_traces.py` com dados fictícios.

## Decisões que ficaram por minha conta

- Mensagens sociais (saudação, agradecimento) entram na taxa geral, porque também podem errar.
  Um exemplo é "as provas começam amanhã" num agradecimento. A taxa também sai sem elas.
- `parcial` conta como erro, para não inflar o número.
- Task no commit: **ENT-02** (relatório de métricas antes e depois).
