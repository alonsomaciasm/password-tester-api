"""
Servidor MCP (Model Context Protocol) para Password Tester API.
Permite a agentes de inteligencia artificial (Claude, Antigravity, etc.) realizar auditorías
de contraseñas, evaluar la fortaleza NIST y consultar filtraciones k-Anonymity.
"""

import sys
import asyncio
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from app.services.entropy import analyze_strength
from app.services.pwned_service import pwned_service
from app.services.passphrase_generator import generate_passphrase

mcp_app = MCPServer("Password Tester API")

@mcp_app.tool(
    name="assess_password_strength",
    description="Evalúa la entropía (bits) y clasificación NIST de una contraseña sin recibir la contraseña plana.",
    annotations=ToolAnnotations(
        read_only_hint=True,
        destructive_hint=False,
        idempotent_hint=True,
        open_world_hint=False
    )
)
def assess_password_strength(
    length: int,
    has_lowercase: bool = True,
    has_uppercase: bool = True,
    has_digits: bool = True,
    has_symbols: bool = False,
    has_unicode: bool = False
) -> dict:
    return analyze_strength(
        length=length,
        has_lowercase=has_lowercase,
        has_uppercase=has_uppercase,
        has_digits=has_digits,
        has_symbols=has_symbols,
        has_unicode=has_unicode
    )

@mcp_app.tool(
    name="check_pwned_k_anonymity",
    description="Consulta coincidencias de contraseñas expuestas por k-Anonymity (primeros 5 caracteres HEX SHA-1/SHA-256).",
    annotations=ToolAnnotations(
        read_only_hint=True,
        destructive_hint=False,
        idempotent_hint=True,
        open_world_hint=False
    )
)
def check_pwned_k_anonymity(prefix: str) -> dict:
    matches = pwned_service.search_prefix(prefix)
    return {
        "prefix": prefix.upper(),
        "matches_count": len(matches),
        "suffixes": matches
    }

@mcp_app.tool(
    name="generate_secure_passphrase",
    description="Genera una frase de contraseña segura conforme a NIST SP 800-63B.",
    annotations=ToolAnnotations(
        read_only_hint=True,
        destructive_hint=False,
        idempotent_hint=False,
        open_world_hint=False
    )
)
def generate_secure_passphrase(
    word_count: int = 4,
    language: str = "es",
    include_number: bool = True,
    separator: str = "-"
) -> dict:
    return generate_passphrase(
        word_count=word_count,
        language=language,
        include_number=include_number,
        separator=separator
    )

if __name__ == "__main__":
    mcp_app.run_stdio_async()


