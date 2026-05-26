# youtube-transcript-mcp

MCP server que extrai transcrições de vídeos do YouTube pelo link ou ID. Funciona com legendas manuais e automáticas, em português e inglês.

## Pré-requisitos

- Python 3.8+
- Claude Code

## Instalação

**1. Clone o repositório**

```bash
git clone https://github.com/SEU_USUARIO/youtube-transcript-mcp.git
cd youtube-transcript-mcp
```

**2. Instale as dependências**

```bash
pip install -r requirements.txt
```

**3. Adicione ao Claude Code**

Edite (ou crie) o arquivo `~/.claude/.mcp.json` e adicione a entrada `youtube`:

```json
{
  "mcpServers": {
    "youtube": {
      "command": "python",
      "args": ["/caminho/completo/para/youtube-transcript-mcp/server.py"]
    }
  }
}
```

Substitua `/caminho/completo/para/` pelo caminho real onde você salvou o repositório.

**4. Reinicie o Claude Code**

Feche e abra novamente. A ferramenta `youtube_get_transcript` estará disponível.

## Uso

Basta pedir ao Claude para transcrever um vídeo:

> "Transcreva este vídeo: https://youtube.com/watch?v=..."

A ferramenta aceita:

| Parâmetro | Tipo | Padrão | Descrição |
|---|---|---|---|
| `url` | string | obrigatório | URL do YouTube ou ID do vídeo |
| `preferred_language` | string | `"en"` | Idioma preferido: `"en"` ou `"pt"` |
| `include_timestamps` | bool | `false` | Inclui timestamps `[MM:SS]` na transcrição |

## Observações

- Funciona apenas com vídeos que têm legendas ativadas
- Prioriza legendas manuais sobre as geradas automaticamente
- Se o idioma preferido não estiver disponível, tenta os demais automaticamente