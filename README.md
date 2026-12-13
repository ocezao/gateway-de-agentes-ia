# Gateway de agentes de IA

Um cliente MCP pode ter dezenas de servidores configurados, enquanto cada agente precisa de poucas ferramentas. Este gateway centraliza a descoberta, aplica regras por agente e encaminha chamadas aos servidores autorizados.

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

## O que mudou

A descoberta avalia cada nome real do inventário pela mesma regra usada na execução. Uma concessão como `dados-*` inclui servidores adicionados depois da configuração, respeitando exclusões. A comparação diferencia maiúsculas de minúsculas também no Windows.

Uma lista explícita vazia em `allow.tools` bloqueia todas as ferramentas daquele servidor. Se a entrada for omitida, vale a concessão implícita de ferramentas do servidor autorizado, sujeita às negações. A versão também remove a criação automática do arquivo de depuração e substitui os fluxos de publicação de pacotes da origem por testes e build.

## Instalação

Use Git e uv em um terminal POSIX. O arquivo `uv.lock` fixa as dependências da versão testada.

```sh
git clone https://github.com/ocezao/gateway-de-agentes-ia.git
cd gateway-de-agentes-ia
uv sync --locked --python 3.12
uv run --frozen agent-mcp-gateway --help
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

Com Python 3.12 no Windows, a suíte registrou 480 testes aprovados e dois pulados, relativos ao observador de diretórios inexistentes e à permissão para links simbólicos. O build gerou wheel e distribuição de fontes. As integrações externas dependem dos serviços e das credenciais escolhidos pelo operador.

O identificador informado pelo cliente participa da decisão. Restrinja quem pode definir esse valor, mantenha as regras fora do alcance de escrita dos agentes e proteja os registros. Use esta adaptação em ambiente controlado. Após atualizar o lockfile, a auditoria local ainda apontou `PYSEC-2026-2475` e `PYSEC-2026-2476` para FastMCP 2.x e `PYSEC-2026-2447` para DiskCache. Os dois primeiros indicavam correção a partir de FastMCP 3.2.0, que exige migração da API. O último estava sem versão corrigida indicada pelo auditor.

## Origem, licença e manutenção

Adaptação independente de [roddutra/agent-mcp-gateway](https://github.com/roddutra/agent-mcp-gateway), a partir do [commit a1d664a](https://github.com/roddutra/agent-mcp-gateway/commit/a1d664a4129bb6358b3cc9045f0095f2f32f127e). O histórico da branch de origem e o aviso de copyright de Rodrigo Franken Dutra estão preservados. Distribuição sob a [licença MIT](LICENSE). Ao redistribuir cópias ou partes substanciais, inclua o aviso de copyright e o texto da licença.

**Mantenedor da adaptação** — Cesar Augusto Machado · [GitHub](https://github.com/ocezao) · [LinkedIn](https://www.linkedin.com/in/cesarmachadoia/)

Desenvolvimento assistido por IA. As mudanças desta versão estão descritas acima e registradas nos commits posteriores à base original.
