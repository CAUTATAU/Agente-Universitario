"""Mede o tamanho do prefixo fixo (system prompt + tool specs) enviado ao modelo."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

try:
    from app.agent.agent_factory import create_agent
    agent = create_agent()
except ImportError:  # antes da Tarefa 3 o agente vive em app/agent/test.py
    from app.agent.test import agent


def estimate_tokens(text: str) -> int:
    return int(len(text) / 3.5)  # aproximacao para pt-BR/JSON


prompt = agent.system_prompt or ""
tools_json = json.dumps(agent.tool_registry.get_all_tool_specs(), default=str, ensure_ascii=False)

print(f"system_prompt: {len(prompt)} chars (~{estimate_tokens(prompt)} tokens)")
print(f"tool_specs ({len(agent.tool_registry.get_all_tool_specs())} tools): "
      f"{len(tools_json)} chars (~{estimate_tokens(tools_json)} tokens)")
print(f"prefixo fixo total: ~{estimate_tokens(prompt) + estimate_tokens(tools_json)} tokens")
