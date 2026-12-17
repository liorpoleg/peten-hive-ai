# ruff: noqa: RUF012
# RUF012: django requires mutable class default, so we can't not use that

import uuid
from collections.abc import Iterable
from typing import Any
from urllib.request import DataHandler, Request

from django.core.files.uploadedfile import SimpleUploadedFile, UploadedFile
from django.core.validators import RegexValidator
from django.db import models
from rest_framework.exceptions import ValidationError
from rest_framework.fields import ChoiceField, to_choices_dict
from rest_framework.serializers import FileField

COLOR_REGEX = r"^#(?:[0-9a-fA-F]{6})$"


class ColorField(models.CharField[str, str]):
    default_validators = [RegexValidator(COLOR_REGEX)]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs["max_length"] = 7
        super().__init__(*args, **kwargs)


class PathField(models.CharField[str, str]):
    default_validators = [RegexValidator(r"[-<>:/\\|\"?*]+", inverse_match=True)]


class Base64FileField(FileField):
    def to_internal_value(self, data: Any) -> UploadedFile:
        """File uploading using base64

        Args:
            data (Any): data url - see https://developer.mozilla.org/en-US/docs/Web/HTTP/Basics_of_HTTP/Data_URLs

        Raises:
            ValidationError: If an invalid file is supplied

        Returns:
            UploadedFile: The file in a format django is willing to save to DB
        """
        if not isinstance(data, str) or not data.startswith("data:"):
            raise ValidationError("Invalid url, only supporting data urls.")
        if data == "data:":
            return SimpleUploadedFile(name=str(uuid.uuid4()), content=b"", content_type="application/x-empty")
        try:
            # S310: we check that this is only a data: url, which is safe even though it's not http/s.
            parsed = DataHandler().data_open(Request(data))  # noqa: S310
            content = parsed.read()
            headers = parsed.headers.get_content_type()
        except ValueError as e:
            raise ValidationError(f"Invalid file: {e}") from None
        return SimpleUploadedFile(name=str(uuid.uuid4()), content=content, content_type=headers)


class IntegerChoiceField(ChoiceField):
    def __init__(self, choices: Iterable[Any], **kwargs: Any) -> None:
        # Set the original .choices to the labels, so that the API Schema types this correctly
        super().__init__([(choice.label, choice.label) for choice in choices], **kwargs)
        self._internal_choices = to_choices_dict(choices)

    def to_internal_value(self, data: str) -> int:  # type: ignore[override]
        """Convert the input string to its corresponding integer value."""
        for choice in self._internal_choices:
            if data in (choice.label, choice.value):
                return choice.value  # type: ignore[no-any-return]

        raise ValidationError(
            f"Invalid choice: {data}. Valid options are: {', '.join([choice.label for choice in self._internal_choices])}",
        )

    def to_representation(self, value: int) -> str:  # type: ignore[override]
        """Convert the internal integer value back to its string representation."""
        return self._internal_choices[value].label  # type: ignore[no-any-return]
