"""
Pruebas unitarias para las herramientas MCP (Model Context Protocol)
y verificación de sus anotaciones / hints (readOnlyHint, destructiveHint, idempotentHint, openWorldHint).
"""

from app.mcp_server import (
    mcp_app,
    assess_password_strength,
    check_pwned_k_anonymity,
    generate_secure_passphrase,
)

def test_mcp_tool_annotations_presence():
    """Verifica que las 3 herramientas tengan registradas todas sus anotaciones explícitamente."""
    tools = mcp_app._tool_manager.list_tools()
    tool_map = {tool.name: tool for tool in tools}

    assert "assess_password_strength" in tool_map
    assert "check_pwned_k_anonymity" in tool_map
    assert "generate_secure_passphrase" in tool_map

    for name, tool in tool_map.items():
        assert tool.annotations is not None, f"Herramienta {name} sin annotations"
        assert isinstance(tool.annotations.read_only_hint, bool), f"{name}: read_only_hint no es booleano"
        assert isinstance(tool.annotations.destructive_hint, bool), f"{name}: destructive_hint no es booleano"
        assert isinstance(tool.annotations.idempotent_hint, bool), f"{name}: idempotent_hint no es booleano"
        assert isinstance(tool.annotations.open_world_hint, bool), f"{name}: open_world_hint no es booleano"

def test_assess_password_strength_tool():
    """Prueba unitaria para la herramienta assess_password_strength."""
    result = assess_password_strength(
        length=16,
        has_lowercase=True,
        has_uppercase=True,
        has_digits=True,
        has_symbols=True,
        has_unicode=False
    )
    assert isinstance(result, dict)
    assert result["length"] == 16
    assert result["entropy_bits"] > 80
    assert "rating" in result

def test_check_pwned_k_anonymity_tool():
    """Prueba unitaria para la herramienta check_pwned_k_anonymity."""
    result = check_pwned_k_anonymity(prefix="21BD1")
    assert isinstance(result, dict)
    assert result["prefix"] == "21BD1"
    assert "matches_count" in result
    assert "suffixes" in result

def test_generate_secure_passphrase_tool():
    """Prueba unitaria para la herramienta generate_secure_passphrase."""
    result = generate_secure_passphrase(
        word_count=4,
        language="es",
        include_number=True,
        separator="-"
    )
    assert isinstance(result, dict)
    assert result["language"] == "es"
    assert result["word_count"] == 4
    assert "passphrase" in result
