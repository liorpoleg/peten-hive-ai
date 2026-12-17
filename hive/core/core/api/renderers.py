# ruff: noqa: ARG002
# ARG002: `render` function's base signature has arguments we don't need.

from collections.abc import Mapping
from typing import Any

from rest_framework import renderers


class ZIPRenderer(renderers.BaseRenderer):
    media_type = "application/zip"
    format = "zip"
    charset = None
    render_style = "binary"

    def render(
        self,
        data: Any,
        accepted_media_type: str | None = None,
        renderer_context: Mapping[str, Any] | None = None,
    ) -> Any:
        if type(data) is not str:
            return b""
        return data


class PDFRenderer(renderers.BaseRenderer):
    media_type = "application/pdf"
    format = "pdf"
    charset = None
    render_style = "binary"

    def render(
        self,
        data: Any,
        accepted_media_type: str | None = None,
        renderer_context: Mapping[str, Any] | None = None,
    ) -> Any:
        if type(data) is not str:
            return b""
        return data


class DownloadRenderer(renderers.BaseRenderer):
    media_type = "application/octet-stream"
    format = "octet-stream"
    charset = None
    render_style = "binary"

    def render(
        self,
        data: Any,
        accepted_media_type: str | None = None,
        renderer_context: Mapping[str, Any] | None = None,
    ) -> Any:
        if type(data) is not str:
            return b""
        return data
