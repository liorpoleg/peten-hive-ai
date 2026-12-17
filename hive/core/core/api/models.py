import uuid
from typing import TypeVar

from django.contrib.postgres.fields import ArrayField
from django.db import connection, models
from django.db.models import Func, Manager, Model

MT = TypeVar("MT", bound=Model)


class ArrayAppend(Func):
    function = "array_append"
    template = "%(function)s(%(expressions)s)"
    output_field = ArrayField(base_field=models.IntegerField())


class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TruncateManager(Manager[MT]):
    def truncate(self) -> None:
        with connection.cursor() as cursor:
            # SLF001: we need _meta for getting the db table name
            cursor.execute(f"TRUNCATE TABLE {self.model._meta.db_table} RESTART IDENTITY CASCADE;")  # noqa: SLF001
