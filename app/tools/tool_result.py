"""Empacota o retorno dos adapters no formato de ToolResult do Strands.

Sem isso, strands/tools/decorator.py:517 faz `{"text": str(result)}` em qualquer dict
devolvido pela tool - ou seja, o repr do Python, com aspas simples e True/False/None.
Duas consequencias:

1. O Langfuse recebe uma string opaca e mostra tudo como texto corrido, em vez de um
   objeto navegavel com a lista indexada por posicao.
2. O MODELO tambem le esse repr. JSON de verdade e o formato que ele interpreta melhor.

Devolvendo o formato completo ({"status", "content"}), o decorator respeita os content
blocks (decorator.py:506) e o bloco `json` chega estruturado nas duas pontas.
"""
from typing import Any

from strands.types.tools import ToolResult


def resultado_json(dados: Any, sucesso: bool | None = None) -> ToolResult:
    """Envelopa a resposta de um adapter num ToolResult com bloco JSON.

    Args:
        dados: o dict que o adapter devolveu ({"success", "message", "result"}).
        sucesso: sobrepoe o status. Por padrao, deriva do campo "success" dos adapters -
            uma falha de API vira status "error", que e o sinal que o modelo usa para
            tratar o problema em vez de inventar dados.
    """
    if sucesso is None:
        sucesso = dados.get("success", True) if isinstance(dados, dict) else True

    return {
        "status": "success" if sucesso else "error",
        "content": [{"json": dados}],
    }
