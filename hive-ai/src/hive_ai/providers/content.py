"""Translate provider-neutral submission files into OpenAI content items."""

from __future__ import annotations

from typing import Any

from hive_ai.providers.base import GenerationFile, GenerationRequest

_RASTER_IMAGE_TYPES = frozenset({"image/gif", "image/jpeg", "image/png", "image/webp"})


def _data_url(file: GenerationFile) -> str:
    return f"data:{file.media_type};base64,{file.data_base64}"


def responses_input(request: GenerationRequest) -> str | list[dict[str, Any]]:
    """Return Responses API input, preserving the compact text-only shape when possible."""
    if not request.files:
        return request.user_prompt
    content: list[dict[str, Any]] = [{"type": "input_text", "text": request.user_prompt}]
    for file in request.files:
        if file.media_type in _RASTER_IMAGE_TYPES:
            content.append({"type": "input_image", "image_url": _data_url(file)})
        else:
            content.append(
                {
                    "type": "input_file",
                    "filename": file.filename,
                    "file_data": _data_url(file),
                },
            )
    return [{"role": "user", "content": content}]


def chat_user_content(request: GenerationRequest) -> str | list[dict[str, Any]]:
    """Return current OpenAI chat content items for text, images and general files."""
    if not request.files:
        return request.user_prompt
    content: list[dict[str, Any]] = [{"type": "text", "text": request.user_prompt}]
    for file in request.files:
        if file.media_type in _RASTER_IMAGE_TYPES:
            content.append({"type": "image_url", "image_url": {"url": _data_url(file)}})
        else:
            content.append(
                {
                    "type": "file",
                    "file": {
                        "filename": file.filename,
                        "file_data": _data_url(file),
                    },
                },
            )
    return content
