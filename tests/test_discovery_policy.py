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
    result = await list_servers(agent_id="leitor", include_metadata=True)
    assert [server["name"] for server in result] == ["dados-publicos"]
    assert await list_servers(agent_id="desconhecido") == []
    with pytest.raises(ToolError, match="cannot access"):
        await execute_tool(agent_id="leitor", server="dados-rh", tool="ler", args={})
    proxy.call_tool.assert_not_called()


@pytest.mark.asyncio
async def test_discovery_reflects_inventory_changes():
    proxy = Mock()
    proxy.get_servers_config.side_effect = [{}, {"base-nova": {"command": "local"}}]
    rules = {"agents": {"leitor": {"allow": {"servers": ["base-*"]}}}}
    initialize_gateway(PolicyEngine(rules), {}, proxy)
    assert await list_servers(agent_id="leitor") == []
    assert (await list_servers(agent_id="leitor"))[0]["name"] == "base-nova"


@pytest.mark.parametrize("deny", ["ler_*", "ler_?", "ler_[abc]", "ler_[!z]"])
def test_denial_and_diagnostic_agree_even_with_exact_allow(deny):
    rules = {"agents": {"ana": {
        "allow": {"servers": ["dados"], "tools": {"dados": ["ler_a"]}},
        "deny": {"tools": {"dados": [deny]}},
    }}}
    engine = PolicyEngine(rules)
    assert not engine.can_access_tool("ana", "dados", "ler_a")
    reason = engine.get_policy_decision_reason("ana", "dados", "ler_a")
    assert f"denied by pattern '{deny}'" in reason


def test_implicit_and_pattern_permissions_are_explained():
    rules = {"agents": {"ana": {"allow": {
        "servers": ["dados", "publico"], "tools": {"dados": ["ler_?"]},
    }}}}
    engine = PolicyEngine(rules)
    for server, tool, expected in [
        ("dados", "ler_a", "allowed by pattern"),
        ("publico", "ler_ab", "implicitly allowed"),
    ]:
        assert engine.can_access_tool("ana", server, tool)
        assert expected in engine.get_policy_decision_reason("ana", server, tool)
    assert not engine.can_access_tool("ana", "dados", "ler_ab")


@pytest.mark.asyncio
async def test_discovery_via_in_memory_mcp():
    from fastmcp import Client
    from src.gateway import gateway

    rules = {"agents": {"ana": {
        "allow": {"servers": ["dados-*"]},
        "deny": {"servers": ["dados-rh"]},
    }}}
    proxy = Mock()
    proxy.get_servers_config.return_value = {
        "dados-publicos": {"command": "local"},
        "dados-rh": {"command": "restrito"},
    }
    initialize_gateway(PolicyEngine(rules), {}, proxy)
    async with Client(gateway) as client:
        tools = {item.name for item in await client.list_tools()}
        assert {"list_servers", "get_server_tools", "execute_tool"} <= tools
        result = await client.call_tool("list_servers", {"agent_id": "ana"})
        assert [item["name"] for item in result.data] == ["dados-publicos"]
        with pytest.raises(ToolError, match="cannot access"):
            await client.call_tool("execute_tool", {
                "agent_id": "ana", "server": "dados-rh", "tool": "ler", "args": {},
            })
    proxy.call_tool.assert_not_called()
