# Métricas a partir dos traces — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Um script que lê os traces de um período no Langfuse e imprime latência, isolamento e taxa de acerto contra o gabarito, gravando o acerto como score em cada trace.

**Architecture:** Um único arquivo `scripts/metricas_traces.py`. As funções puras de cálculo (testadas) ficam separadas da parte de I/O: o HTTP da API v2 do Langfuse, a leitura do CSV e o envio dos scores.

**Tech Stack:** Python 3, `requests`, `langfuse==4.15.4` (só o `create_score`), `python-dotenv`, pytest.

**Spec:** `docs/superpowers/specs/2026-11-11-metricas-outubro-design.md`

## Global Constraints

- Leitura pela `GET {LANGFUSE_BASE_URL}/api/public/v2/observations`, com `fields=core,basic,io`, paginando por `meta.cursor`. Não usar `run_batched_evaluation` nem `/api/public/traces`, que respondem 410 na v4.
- Uma conversa é a observação com `isRootObservation == true`.
- O nome do aluno vem do contexto da sessão: regex `Aluno: ([^.]+)\.` no `input` de alguma observação do trace, cortando em `" — "` (o curso).
- O gabarito é um CSV com `;` e BOM (`utf-8-sig`), colunas `n;trace_id;sessao;categoria;pergunta;tool_esperada;tools_chamadas;resposta_esperada;veredito;motivo`.
- Taxa = `certo / (linhas - nao_avaliavel)`. `parcial` e `sem_resposta` contam como erro.
- Score: `name="acerto_gabarito"`, `data_type="BOOLEAN"`, `value` 1.0/0.0, `comment=motivo`, `score_id=f"acerto-{trace_id}"`. O ID fixo faz a segunda rodada sobrescrever a primeira em vez de duplicar.
- Nenhum dado de aluno é impresso além de IDs: a saída vai para o `docs/metrics`.

## Review Focus

- Trace sem observação raiz (outubro tem um): sai das conversas e a contagem é impressa, sem quebrar. → teste em Task 1.
- `latency` nula numa raiz: fica fora dos percentis. → teste em Task 1.
- Conversa sem nome no contexto (sessão sem token): não conta como aluno com dois nomes nem como vazamento. → teste em Task 1.
- Linha do gabarito com `trace_id` que não está no período: é avisada e não recebe score. → Task 2, step 3.
- Rodar `--enviar-scores` duas vezes não duplica scores (`score_id` fixo). → Task 2, step 3.

---

### Task 1: Cálculos puros

**Files:**
- Create: `scripts/metricas_traces.py`
- Test: `test/test_metricas_traces.py`

**Interfaces:**
- Produces:
  - `conversas(observacoes: list[dict]) -> tuple[list[dict], int]`: devolve as conversas e quantos traces ficaram sem raiz. Cada conversa tem `trace_id, session_id, user_id, nome (str|None), latencia (float|None), tem_tool (bool), vazia (bool: a resposta da raiz sem texto, que em outubro foi o serviço sendo desligado), texto_saida (str, os outputs do trace serializados em minúsculas)`.
  - `percentil(valores: list[float], p: float) -> float`: nearest-rank, `sorted(v)[ceil(p*n)-1]`.
  - `resumo_latencia(conversas: list[dict]) -> dict[str, dict]`: chaves `"geral"`, `"com tool"` e `"sem tool"`, cada uma com `{"n", "p50", "p95", "max"}`, ignorando latência nula e conversas `vazia`.
  - `checa_isolamento(conversas: list[dict]) -> dict`: devolve `{"alunos", "sessoes", "conversas", "sessoes_com_mais_de_um_aluno": list, "alunos_com_mais_de_um_nome": list, "vazamentos": list[(trace_id, outro_user_id)], "passou": bool}`.
  - `taxa_acerto(linhas: list[dict]) -> dict`: devolve `{"certo", "avaliaveis", "taxa"}`. A taxa é a fração de 0 a 1, ou `None` sem avaliáveis.

- [ ] **Step 1: Write the failing tests** em `test/test_metricas_traces.py` (importa `scripts.metricas_traces`; adicionar `sys.path` como o `smoke_test.py` faz, se preciso):
  - `test_percentil_nearest_rank`: `percentil([1,2,3,4,5,6,7,8,9,10], 0.5) == 5` e `percentil(..., 0.95) == 10`.
  - `test_conversas_ignora_trace_sem_raiz_e_conta`: duas raízes mais um trace só com GENERATION dão `len(convs) == 2` e `sem_raiz == 1`; o nome é lido de `"[contexto da sessão] Aluno: Ana Souza — Direito."` como `"Ana Souza"`.
  - `test_resumo_latencia_ignora_nula_e_separa_tool`: latências `[1.0, None, 3.0]`, com só a de 3.0 tendo tool, dão `geral.n == 2` e `com tool.p50 == 3.0`.
  - `test_isolamento_passa_com_alunos_separados` e `test_isolamento_detecta_vazamento`: o nome completo do aluno B no `texto_saida` de uma conversa do A dá `passou is False` e `vazamentos == [(trace_do_A, "B")]`.
  - `test_isolamento_detecta_sessao_com_dois_alunos`.
  - `test_isolamento_ignora_conversa_sem_nome`: `nome=None` não quebra e `passou is True`.
  - `test_taxa_exclui_nao_avaliavel_e_conta_parcial_como_erro`: vereditos `certo, parcial, sem_resposta, nao_avaliavel` dão `certo == 1`, `avaliaveis == 3` e `taxa == 1/3`.

- [ ] **Step 2: Run** `.venv\Scripts\python.exe -m pytest test/test_metricas_traces.py -v` → FAIL (módulo inexistente).

- [ ] **Step 3: Implement** as cinco funções em `scripts/metricas_traces.py`.

- [ ] **Step 4: Run** o mesmo comando → PASS. Depois `.venv\Scripts\python.exe -m pytest test/ -v`: toda a suíte passa.

### Task 2: CLI, scores e relatório

**Files:**
- Modify: `scripts/metricas_traces.py`
- Modify: `docs/metrics/README.md` (nova seção no fim), `CLAUDE.md` (um comando na seção Comandos)

**Interfaces:**
- Consumes: as funções da Task 1.
- Produces: `main()` com argparse `--de AAAA-MM-DD`, `--ate AAAA-MM-DD`, `--gabarito CAMINHO` e `--enviar-scores`.

- [ ] **Step 1: Implement `baixa_observacoes(de: str, ate: str) -> list[dict]`**: `requests.get` com auth básica `(LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY)` lidos via `dotenv_values(".env")` com fallback em `os.environ`, `timeout=60` e `raise_for_status()`.
- [ ] **Step 2: Implement `main()`**: imprime em Markdown três tabelas (latência; isolamento; acerto geral, sem social e por categoria) e a contagem de traces sem raiz.
- [ ] **Step 3: Implement `envia_scores(linhas, trace_ids_do_periodo)`**: só para os `trace_id` presentes no período (os ausentes são avisados), usando `Langfuse().create_score(...)` com os valores das Global Constraints e `flush()` no fim. Rodar duas vezes não pode duplicar.
- [ ] **Step 4: Run** `.venv\Scripts\python.exe scripts\metricas_traces.py --de 2026-10-01 --ate 2026-11-01 --gabarito docs/metrics/gabarito-outubro.csv --enviar-scores` → as três tabelas, 99 conversas, 14 alunos, `passou` verdadeiro e 74,2% de acerto (69/93: as 4 respostas vazias são `nao_avaliavel`).
- [ ] **Step 5: Verify** na API v3 de scores (`GET /api/public/v3/scores?name=acerto_gabarito`, paginando por cursor; a v2 responde 410) que 93 scores existem (só linhas avaliáveis recebem score). Depois rodar de novo e conferir que continuam 93.
- [ ] **Step 6: Record** as tabelas em `docs/metrics/README.md` (seção "Qualidade — traces de outubro"), com a metodologia em 3 linhas e os padrões de erro, e a linha de comando no `CLAUDE.md`.
- [ ] **Step 7: Commit** na `dev`: `.gitignore`, script, teste, docs e spec/plano, com a mensagem `added quality metrics from october traces ENT-02`. O CSV do gabarito NÃO entra.
