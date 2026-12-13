"""Exercita a ferramenta MCP com regras reais e inventário em memória."""
from unittest.mock import Mock

import pytest
from fastmcp.exceptions import ToolError

from src.gateway import execute_tool, initialize_gateway, list_servers
from src.policy import PolicyEngine


@pytest.mark.asyncio
@pytest.mark.parametrize("grant", ["*", "dados-*"])
async def test_discovery_applies_exclusions_before_returning_metadata(grant):
    rules = {"agents": {"leitor": {
        "allow": {"servers": [grant]},
        "deny": {"servers": ["dados-rh", "*-privado", "fiscal"]},
    }}}
    proxy = Mock()
    proxy.get_servers_config.return_value = {
        "dados-publicos": {"command": "local"},
        "dados-rh": {"url": "https://interno.invalid"},
        "dados-privado": {"command": "restrito"},
        "fiscal": {"command": "financeiro"},
    }
    initialize_gateway(PolicyEngine(rules), {}, proxy)
    result = await list_servers.fn(agent_id="leitor", include_metadata=True)
    assert [server["name"] for server in result] == ["dados-publicos"]
    assert await list_servers.fn(agent_id="desconhecido") == []
    with pytest.raises(ToolError, match="cannot access"):
        await execute_tool.fn(agent_id="leitor", server="dados-rh", tool="ler", args={})
    proxy.call_tool.assert_not_called()


@pytest.mark.asyncio
async def test_discovery_reflects_inventory_changes():
    proxy = Mock()
    proxy.get_servers_config.side_effect = [{}, {"base-nova": {"command": "local"}}]
    rules = {"agents": {"leitor": {"allow": {"servers": ["base-*"]}}}}
    initialize_gateway(PolicyEngine(rules), {}, proxy)
    assert await list_servers.fn(agent_id="leitor") == []
    assert (await list_servers.fn(agent_id="leitor"))[0]["name"] == "base-nova"
