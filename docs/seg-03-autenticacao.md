# SEG-03 — Autenticação do aluno (notas para a Sprint 3)

Levantamento feito em 30/08/2026, com o agente já em produção. O objetivo aqui é registrar
o que foi **medido**, não o que se supõe, para a task não começar do zero.

## Como o token funciona hoje

```
POST /chat {"message": "...", "session_id": "5585...", "token": "<JWT>"}
                                                          │
                          session_registry.get_agent() ───┤ grava em agent.state["token"]
                                                          │
                          resolve_token(agent) ───────────┘ tools leem daí
                                    │
                                    └── se não houver, cai em os.getenv("STUDENT_TOKEN")
```

A parte multiusuário **já funciona**: cada `session_id` tem seu próprio `Agent`, então cada
aluno carrega o próprio token, e o token da requisição tem precedência sobre a env.
Verificado em produção — um token inválido explícito faz a consulta falhar, em vez de cair
no fallback.

## Problema 1 — requisição sem token responde com dados de outra pessoa

Chamada real contra produção, **sem o campo `token`**:

```
POST /chat {"message":"Quais sao minhas notas?","session_id":"teste-sem-token"}
→ 200 | tabela de notas da aluna do STUDENT_TOKEN (nome, notas, frequência, situação)
```

Não é uma autenticação que dá para burlar — é a ausência dela. Como o `STUDENT_TOKEN` vive no
SSM e vale para o container inteiro, qualquer chamada sem token (bug no lado que chama, mensagem
que chega antes do login, campo vazio) entrega silenciosamente o boletim de uma aluna real.
Sem erro e sem log de alerta.

**Encaminhamento:** tornar `token` obrigatório no `MessageRequest` e responder `401` sem ele.
Manter o fallback apenas fora de produção, atrás de uma env explícita (`ALLOW_DEV_TOKEN`),
para não perder a conveniência local. Vale logar em nível `warning` toda vez que o fallback
for usado — assim ele nunca passa despercebido.

## Problema 2 — o JWT expira e a sessão dura dias

O `STUDENT_TOKEN` do `.env` expirou durante o próprio dia de trabalho (`401 Token inválido ou
expirado`) e foi preciso gerar outro pelo `/auth/login`. No WhatsApp uma conversa se estende por
dias, então o token vai vencer **no meio** da sessão, não entre sessões.

**Encaminhamento:** decidir entre validar `exp` na entrada e pedir novo login, ou guardar um
refresh token na sessão e renovar sozinho. A segunda opção é melhor para o aluno, mas depende de
a API do time expor refresh — hoje só existe `/auth/login` (`matricula` + `senha`).

## O que já está pronto do lado da equipe

- A API acadêmica expõe `POST /auth/login`, `POST /whatsapp/session` e `POST /webhook/whatsapp`.
- O `session_id` do agente é o telefone do aluno (era o campo `phone` na versão antiga do
  `/chat`), então o mapeamento **telefone → sessão → token** já está natural.
- O token nunca entra no schema das tools nem no system prompt (invariante 2 do `CLAUDE.md`),
  então trocá-lo por sessão não tem custo em tokens nem risco de vazar na resposta do modelo.

## Fora do escopo desta nota, mas relacionado

O ALB só tem listener HTTP:80. Enquanto não houver HTTPS (listener 443 + certificado ACM +
liberação da porta no security group), o JWT trafega em texto claro pela internet. Autenticar
melhor e continuar transmitindo sem TLS resolve metade do problema.
