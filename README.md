# Gateway de agentes de IA

[![Validação em main](https://github.com/ocezao/gateway-de-agentes-ia/actions/workflows/validacao.yml/badge.svg?branch=main)](https://github.com/ocezao/gateway-de-agentes-ia/actions/workflows/validacao.yml)

Gateway MCP para limitar os servidores e as ferramentas que cada agente consegue consultar ou executar. As regras ficam em JSON e podem ser recarregadas durante o uso.

[Políticas de descoberta](https://github.com/ocezao/gateway-de-agentes-ia/commit/911300735feb2ce76bdb33ab33c77c69e8ff7120) · [Contrato MCP](https://github.com/ocezao/gateway-de-agentes-ia/commit/a38dad502731a89913017076679fbf78febca7b9) · [Testes](tests/test_discovery_policy.py) · [Execução de referência](https://github.com/ocezao/gateway-de-agentes-ia/actions/runs/49121243702)

## Quando uma permissão entra em conflito com uma exclusão

O projeto de origem já reunia servidores MCP atrás de um proxy. Nesta adaptação, a descoberta percorre o inventário atual e a política resolve tanto a decisão quanto o motivo registrado para cada ferramenta.

| Regra de exemplo | Efeito observado |
| --- | --- |
| Servidores `dados-*` com exclusão de `dados-rh` | A descoberta omite RH e a execução falha antes de chegar ao proxy. |
| Permitir `ler_a` e negar `ler_[abc]` | A negação prevalece. O diagnóstico identifica o padrão que bloqueou a chamada. |
| Servidor permitido e `allow.tools` com lista vazia para ele | Nenhuma ferramenta disponível. Omitir a entrada permite as ferramentas sem negação. |

A correção unifica a interpretação de `*`, `?` e classes de caracteres. Confira regras antigas antes da migração, pois esses caracteres têm significado especial. O [motor de políticas](src/policy.py) diferencia maiúsculas de minúsculas em todas as plataformas.

## Arquitetura

O processo Python 3.12 usa FastMCP para expor as ferramentas `list_servers`, `get_server_tools` e `execute_tool`. O `PolicyEngine` avalia as permissões e o `ProxyManager` mantém o inventário dos serviços configurados. Watchdog observa alterações nos arquivos de configuração. A auditoria registra decisões em JSONL.

```mermaid
flowchart LR
    A[Cliente MCP] --> B[Gateway FastMCP]
    B --> C[Política do agente]
    D[Regras JSON] -->|Recarga| C
    C -->|Acesso permitido| E[Proxy MCP]
    C -->|Negação| F[Erro de autorização]
    E --> G[Servidores stdio ou HTTP]
    B --> H[Auditoria JSONL]
```

## Instalação

Use Git e uv em um terminal POSIX. O arquivo `uv.lock` fixa as dependências da versão testada.

```sh
git clone https://github.com/ocezao/gateway-de-agentes-ia.git
cd gateway-de-agentes-ia
uv sync --locked --python 3.12
uv run --frozen agent-mcp-gateway --help
uv run --frozen python -m pytest tests/test_discovery_policy.py -q
uv run --frozen python -m pytest tests -q
uv build
```

Para iniciar com servidores reais, crie os arquivos locais `.mcp.json` e `.mcp-gateway-rules.json` a partir dos [exemplos](config/). Remova integrações sem uso. Exporte `GATEWAY_MCP_CONFIG` e `GATEWAY_RULES` com os caminhos absolutos dos arquivos e inicie `uv run --frozen agent-mcp-gateway` pelo cliente MCP em stdio. `GATEWAY_AUDIT_LOG` ajusta o destino da auditoria. As chaves dos serviços são opcionais conforme o inventário, como mostra [.env.example](.env.example).

## Exemplo de política

```json
{
  "defaults": {"deny_on_missing_agent": true},
  "agents": {
    "leitor": {
      "allow": {"servers": ["dados-*"], "tools": {"dados-publicos": ["ler_*"]}},
      "deny": {"servers": ["dados-rh", "*-privado"]}
    }
  }
}
```

Em um inventário com `dados-publicos` e `dados-rh`, `list_servers` para `leitor` retorna apenas `dados-publicos`. O agente pode chamar `ler_relatorio` nesse servidor. Para reproduzir a descoberta com inventário simulado, execute `uv run --frozen python -m pytest tests/test_discovery_policy.py -q`.

## Validação e limites

Com Python 3.12 no Windows, a suíte registrou 486 testes aprovados e dois pulados, relativos ao observador de diretórios inexistentes e à permissão para links simbólicos. O build gerou wheel e distribuição de fontes. As integrações externas dependem dos serviços e das credenciais escolhidos pelo operador.

O identificador informado pelo cliente participa da decisão. Restrinja quem pode definir esse valor, mantenha as regras fora do alcance de escrita dos agentes e proteja os registros. Use esta adaptação em ambiente controlado. A migração para FastMCP 3.4.15 retirou o DiskCache do ambiente instalado. A verificação com `pip-audit --path .venv/Lib/site-packages --skip-editable` no Windows não reportou vulnerabilidades conhecidas nas dependências inspecionadas. O próprio pacote editável ficou fora da consulta.

O [teste com cliente MCP](tests/test_discovery_policy.py) abre o transporte em memória, consulta o inventário e tenta executar uma ferramenta no servidor excluído. O proxy simulado não recebe a chamada. Na [suíte Linux](https://github.com/ocezao/gateway-de-agentes-ia/actions/runs/49121243702), 487 testes passaram e um foi pulado.

## Origem, licença e manutenção

Adaptação independente de [roddutra/agent-mcp-gateway](https://github.com/roddutra/agent-mcp-gateway), a partir do [commit a1d664a](https://github.com/roddutra/agent-mcp-gateway/commit/a1d664a4129bb6358b3cc9045f0095f2f32f127e). O histórico da branch de origem e o aviso de copyright de Rodrigo Franken Dutra estão preservados. Distribuição sob a [licença MIT](LICENSE). Ao redistribuir cópias ou partes substanciais, inclua o aviso de copyright e o texto da licença.

**Mantenedor da adaptação** — Cesar Augusto Machado · [GitHub](https://github.com/ocezao) · [LinkedIn](https://www.linkedin.com/in/cesarmachadoia/)

Desenvolvimento assistido por IA. As mudanças desta versão estão descritas acima e registradas nos commits posteriores à base original.
