#!/usr/bin/env python3
"""
MCP Server para extração de transcrições do YouTube.
Busca legendas de qualquer vídeo do YouTube pelo link ou ID.
"""

import re
from typing import Optional
from pydantic import BaseModel, Field, field_validator, ConfigDict
from mcp.server.fastmcp import FastMCP

try:
    from youtube_transcript_api import YouTubeTranscriptApi
except ImportError:
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "youtube-transcript-api"])
    from youtube_transcript_api import YouTubeTranscriptApi

mcp = FastMCP("youtube_mcp")
_api = YouTubeTranscriptApi()


def _extract_video_id(url_or_id: str) -> str:
    """Extrai o ID do vídeo de URLs do YouTube ou retorna o ID diretamente."""
    if re.match(r'^[a-zA-Z0-9_-]{11}$', url_or_id):
        return url_or_id
    match = re.search(r'(?:v=|youtu\.be/|youtube\.com/embed/|youtube\.com/v/)([a-zA-Z0-9_-]{11})', url_or_id)
    if match:
        return match.group(1)
    raise ValueError(f"Não foi possível extrair o ID do vídeo de: {url_or_id}")


class TranscriptInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True, extra='forbid')

    url: str = Field(
        ...,
        description="URL do YouTube ou ID do vídeo (ex: 'https://youtube.com/watch?v=abc123' ou 'abc123')",
        min_length=1
    )
    preferred_language: Optional[str] = Field(
        default="en",
        description="Idioma preferido para a transcrição. 'en' para inglês (padrão), 'pt' para português."
    )
    include_timestamps: bool = Field(
        default=False,
        description="Se deve incluir timestamps no formato [MM:SS] antes de cada trecho."
    )

    @field_validator('url')
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("URL não pode ser vazia")
        return v.strip()


@mcp.tool(
    name="youtube_get_transcript",
    annotations={
        "title": "Buscar Transcrição de Vídeo do YouTube",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True
    }
)
async def youtube_get_transcript(params: TranscriptInput) -> str:
    """
    Busca a transcrição/legenda de um vídeo do YouTube pelo link ou ID.

    Tenta primeiro o idioma preferido (padrão: inglês), depois português,
    depois qualquer idioma disponível. Retorna o texto completo da transcrição.

    Args:
        params (TranscriptInput): Parâmetros de entrada contendo:
            - url (str): URL do YouTube ou ID do vídeo
            - preferred_language (str): Idioma preferido ('en' ou 'pt', padrão: 'en')
            - include_timestamps (bool): Se inclui timestamps (padrão: False)

    Returns:
        str: Transcrição completa do vídeo ou mensagem de erro.

    Examples:
        - Use quando: pegar conteúdo de um vídeo do YouTube pelo link
        - Use quando: extrair insights de vídeos para referências de copy
        - Não use quando: o vídeo não tem legendas ativadas
    """
    try:
        video_id = _extract_video_id(params.url)
    except ValueError as e:
        return f"Erro: {str(e)}. Forneça uma URL válida do YouTube ou um ID de vídeo."

    if params.preferred_language == "pt":
        languages = ["pt", "pt-BR", "en", "en-US"]
    else:
        languages = ["en", "en-US", "pt", "pt-BR"]

    try:
        transcript_list = _api.list(video_id)
        available = list(transcript_list)

        used_language = None
        fetched = None

        for lang in languages:
            for t in available:
                if t.language_code.startswith(lang.split('-')[0]):
                    if not t.is_generated:
                        fetched = _api.fetch(video_id, languages=[t.language_code])
                        used_language = f"{t.language_code} (manual)"
                        break
            if fetched:
                break

        if not fetched:
            for lang in languages:
                for t in available:
                    if t.language_code.startswith(lang.split('-')[0]):
                        fetched = _api.fetch(video_id, languages=[t.language_code])
                        used_language = f"{t.language_code} (automática)"
                        break
                if fetched:
                    break

        if not fetched and available:
            t = available[0]
            fetched = _api.fetch(video_id, languages=[t.language_code])
            used_language = f"{t.language_code} (fallback)"

        if not fetched:
            return (
                f"Erro: Nenhuma transcrição disponível para este vídeo (ID: {video_id}). "
                "O vídeo pode não ter legendas ativadas."
            )

        if params.include_timestamps:
            lines = []
            for s in fetched:
                minutes = int(s.start // 60)
                seconds = int(s.start % 60)
                lines.append(f"[{minutes:02d}:{seconds:02d}] {s.text}")
            text = "\n".join(lines)
        else:
            text = " ".join(s.text for s in fetched)
            text = re.sub(r'\s+', ' ', text).strip()

        return f"Transcrição (idioma: {used_language})\nID do vídeo: {video_id}\n\n{text}"

    except Exception as e:
        return f"Erro ao buscar transcrição do vídeo {video_id}: {str(e)}"


if __name__ == "__main__":
    mcp.run()
