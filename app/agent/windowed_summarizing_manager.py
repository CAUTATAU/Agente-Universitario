"""Janela de historico com sumarizacao (CUS-03).

O SummarizingConversationManager do Strands so sumariza em estouro de contexto;
esta subclasse dispara a sumarizacao proativamente quando o historico passa de
max_messages, mantendo o custo por turno limitado. reduce_context() sumariza os
summary_ratio (30%) mais antigos e preserva as 10 mensagens mais recentes, entao
a chamada interna de sumarizacao nunca re-dispara a janela (sem recursao).
"""
from typing import Any

from strands.agent.conversation_manager import SummarizingConversationManager


class WindowedSummarizingConversationManager(SummarizingConversationManager):
    def __init__(self, max_messages: int = 40, **kwargs: Any):
        super().__init__(**kwargs)
        self.max_messages = max_messages

    def apply_management(self, agent, **kwargs: Any) -> None:
        if len(agent.messages) > self.max_messages:
            self.reduce_context(agent, **kwargs)
