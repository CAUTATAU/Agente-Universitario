"""Roteia mensagens entre Haiku (consultas factuais) e Sonnet (analise) - CUS-07."""
import os
import re

_COMPLEX_PATTERNS = re.compile(
    r"(analis|avali[ae]|compar|projet|proje[çc]|simul|estrat|plane[j]|"
    r"risco|melhor(ar|ia)|dica|conselho|sugest|por ?qu[eê]|explique|entenda|"
    r"o que (preciso|falta)|quanto (preciso|falta))",
    re.IGNORECASE,
)
_COMPLEX_LENGTH = 400


def wants_complex_model(message: str) -> bool:
    if os.getenv("ROUTER_ENABLED", "true").lower() != "true":
        return True  # roteamento desligado: tudo no modelo mais capaz
    if len(message) > _COMPLEX_LENGTH:
        return True
    return bool(_COMPLEX_PATTERNS.search(message))
