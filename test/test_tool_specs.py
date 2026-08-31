import json

from app.tools.desempenho_tool import student_performance, student_performance_unique
from app.tools.disciplinas_tool import student_disciplines
from app.tools.mensalidades_tool import student_bills


def _schema(tool):
    return json.dumps(tool.tool_spec, default=str)


def test_jwt_nao_vaza_no_schema():
    for tool in (student_performance, student_performance_unique, student_disciplines, student_bills):
        assert "eyJhbGciOi" not in _schema(tool)


def test_token_nao_e_parametro():
    props = student_performance.tool_spec["inputSchema"]["json"].get("properties", {})
    assert "token" not in props
    assert "agent" not in props  # parametro especial nao entra no schema


def test_student_profile_nao_expoe_token_no_schema():
    from app.tools.perfil_tool import student_profile

    props = student_profile.tool_spec["inputSchema"]["json"].get("properties", {})
    assert "token" not in props
    assert "agent" not in props


def test_code_continua_sendo_parametro():
    props = student_performance_unique.tool_spec["inputSchema"]["json"]["properties"]
    assert "code" in props
