import mimetypes
import os
import urllib.parse
from typing import Any

from django.http import HttpResponse
from rest_framework.exceptions import NotFound


class FileResponse(HttpResponse):
    """File Response"""

    def __init__(self, name: str, *args: Any, **kwargs: Any) -> None:
        """Inits the response

        Args:
            name (str): name of the file
        """
        super().__init__(*args, status=200, **kwargs)

        if "content_type" not in kwargs:
            mimetype, _ = mimetypes.guess_type(name)
            if mimetype:
                self["Content-Type"] = mimetype

        self["Content-Disposition"] = f'attachment; filename="{name}"'
        self["Cache-Control"] = "no-cache"


class AuthResponse(HttpResponse):
    """X-Auth Response"""

    def __init__(self, name: str, path: str, *args: Any, **kwargs: Any) -> None:
        """Inits the response

        Args:
            name (str): name of the file
            path (str): path to the file from nginx
        """
        super().__init__(*args, status=200, **kwargs)

        if "content_type" not in kwargs:
            mimetype, _ = mimetypes.guess_type(name)
            if mimetype:
                self["Content-Type"] = mimetype
            else:
                self["Content-Type"] = "application/octet-stream"

        self["Content-Disposition"] = f'attachment; filename="{name}"'
        self["Cache-Control"] = "no-cache"
        self["X-Accel-Redirect"] = path.encode("utf-8")


class TransferZipResponse(HttpResponse):
    """Adds Support for NGINX mod_zip"""

    def __init__(
        self,
        zip_name: str,
        folder_name: str,
        fs_path: str,
        url_path: str,
    ) -> None:
        """Inits the response

        Args:
            zip_name (str): name of the zip
            folder_name (str): name of the folder
            fs_path (str): path to the folder from here
            url_path (str): path to the folder from nginx
        """
        self._fs_path = os.path.join(fs_path, folder_name)
        self._url_path = os.path.join(url_path, folder_name)
        self._zip_name = zip_name

        content = self._walk_directory()
        if not content:
            raise NotFound

        super().__init__(content, status=200, content_type="application/zip")

        self["X-Archive-Files"] = "zip"
        self["Content-Disposition"] = f'attachment; filename="{zip_name}.zip"'

    def _walk_directory(
        self,
    ) -> str:
        """Creates a mod_zip entry for every file in a directory.


        Returns:
            str: mod_zip body
        """
        return "\n".join(
            [
                self._create_single_entry(directory, file)
                for directory, _, filenames in os.walk(self._fs_path)
                for file in filenames
            ],
        )

    def _create_single_entry(self, directory: str, file: str) -> str:
        """Creates a single mod_zip body line for a file

        Args:
            directory (str): The path to the current directory
            file (str): The file name

        Returns:
            str: file entry in mod_zip format
        """
        # Calculate real paths to the file
        system_path = os.path.join(directory, file)
        relative_path = os.path.relpath(system_path, self._fs_path)

        # Create data for mod_zip
        size = os.path.getsize(system_path)
        server_path = os.path.join(self._url_path, relative_path)
        file_path = os.path.join(self._zip_name, relative_path)

        return f"- {size} {urllib.parse.quote(server_path)} {file_path}"
