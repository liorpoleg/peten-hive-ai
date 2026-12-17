# ruff: noqa: S608
"""Reusable helpers for converting integer AutoField primary keys to UUIDField.

Overview
--------
Django cannot alter a PK type in-place when other tables hold FK references to it.
The workaround is a six-phase add-copy-swap pattern:

  1. **Add ``uuid`` columns** to every target model and backfill with ``gen_random_uuid()``.
  2. **Add ``uuid`` FK columns** on managed Django FK fields and copy the UUID via
     a single JOIN UPDATE.
  3. **Same for implicit M2M through tables** (pure SQL, since Django doesn't model them).
  4. **Promote PKs** — drop the old int ``id``, rename ``uuid`` → ``id``, set as PK.
     Uses ``CASCADE`` to drop dependent FK constraints (safe because Phase 5/6
     immediately recreate them with the new UUID type).
  5. **Swap FK columns** — drop the old int FK column, rename the UUID FK column
     into its place.
  6. **Same for through tables**, plus re-add FK and unique constraints.

Ordering is critical: all ``uuid`` columns must exist during Phase 2/3 so the
old-int → new-UUID mapping is available for FK backfill. Promoting PKs (Phase 4)
destroys that mapping, so it must come after all backfills are done.

Reversibility
-------------
Every operation has a reverse. On reverse:

- Phase 4 reverse keeps the UUID column (renamed back from ``id`` to ``uuid``)
  alongside a new serial ``id``, preserving the UUID → int mapping.
- Phase 2/3 reverse uses that mapping to repopulate int FK columns from the UUID
  FK columns (which still contain data after Phase 5/6 reverse).
- Phase 1 reverse drops the ``uuid`` columns (no longer needed).

The original int IDs are not preserved (new sequential IDs are assigned), but all
FK relationships are correctly restored.

Usage
-----
::

    from core.api.migrations import convert_pks_to_uuid

    class Migration(migrations.Migration):
        operations = [
            *convert_pks_to_uuid(
                models_to_convert=[
                    dict(app_label="myapp", model_name="mymodel", table_name="myapp_mymodel"),
                ],
                fks=[
                    dict(app_label="myapp", model_name="child", table_name="myapp_child",
                         fk_name="parent", related_app="myapp", related_model="mymodel"),
                ],
                through_tables=[
                    dict(through_table="myapp_mymodel_tags", fk_column="mymodel_id",
                         related_table="myapp_mymodel", unique_columns=("mymodel_id", "tag_id")),
                ],
            ),
        ]

Cross-app FK references
-----------------------
``convert_pks_to_uuid`` can only add/remove fields on models within the calling
migration's app. If another app has a FK pointing to one of the converted models,
handle it in that app's own migrations:

1. A migration **before** the conversion that removes the FK field.
2. A migration **after** the conversion that re-adds it (Django auto-resolves
   the new UUID type from the referenced PK).
"""

import uuid as uuid_mod
from collections.abc import Sequence
from typing import Any

from django.db import migrations, models


def convert_pks_to_uuid(
    models_to_convert: Sequence[dict[str, str]],
    fks: Sequence[dict[str, str]] = (),
    through_tables: Sequence[dict[str, Any]] = (),
) -> list[migrations.operations.base.Operation]:
    """Return migration operations that convert integer PKs to UUID.

    Args:
        models_to_convert: Models whose PK should change.
            Keys: ``app_label``, ``model_name``, ``table_name``.
        fks: FK fields (within the same app) that reference one of the models above.
            Keys: ``app_label``, ``model_name``, ``table_name``,
            ``fk_name`` (Django field name, not DB column),
            ``related_app``, ``related_model``.
        through_tables: Implicit M2M through tables whose FK references a converted model.
            Keys: ``through_table``, ``fk_column``, ``related_table``,
            ``unique_columns`` (tuple of column names for the unique constraint).
    """
    ops: list[migrations.operations.base.Operation] = []

    # Phase 1 — add a ``uuid`` column to each model and populate it
    for m in models_to_convert:
        ops.extend(
            [
                migrations.AddField(
                    model_name=m["model_name"],
                    name="uuid",
                    field=models.UUIDField(null=True, default=uuid_mod.uuid4),
                ),
                migrations.RunSQL(
                    f"UPDATE {m['table_name']} SET uuid = gen_random_uuid();",
                    migrations.RunSQL.noop,
                ),
                migrations.AlterField(
                    model_name=m["model_name"],
                    name="uuid",
                    field=models.UUIDField(default=uuid_mod.uuid4),
                ),
            ]
        )

    # Phase 2 — add a UUID FK column next to each int FK and copy the mapping
    for fk in fks:
        fk_column = f"{fk['fk_name']}_id"
        uuid_column = f"{fk['fk_name']}_uuid"
        related_table = f"{fk['related_app']}_{fk['related_model']}"
        ops.extend(
            [
                migrations.AddField(
                    model_name=fk["model_name"],
                    name=uuid_column,
                    field=models.UUIDField(null=True),
                ),
                _backfill_uuid_fk(fk["table_name"], fk_column, uuid_column, related_table),
            ]
        )

    # Phase 3 — same for implicit M2M through tables (pure SQL, Django doesn't model them)
    for tt in through_tables:
        uuid_column = f"{tt['fk_column']}_uuid"
        ops.extend(
            [
                migrations.RunSQL(
                    f"ALTER TABLE {tt['through_table']} ADD COLUMN {uuid_column} uuid;",
                    f"ALTER TABLE {tt['through_table']} DROP COLUMN IF EXISTS {uuid_column};",
                ),
                _backfill_uuid_fk(tt["through_table"], tt["fk_column"], uuid_column, tt["related_table"]),
            ]
        )

    # Phase 4 — promote ``uuid`` to PK (drop old int ``id``, rename, add PK constraint)
    ops.extend(
        migrations.SeparateDatabaseAndState(
            database_operations=[_promote_uuid_to_pk(m["table_name"])],
            state_operations=[
                migrations.RemoveField(model_name=m["model_name"], name="uuid"),
                migrations.AlterField(
                    model_name=m["model_name"],
                    name="id",
                    field=models.UUIDField(primary_key=True, default=uuid_mod.uuid4, editable=False, serialize=False),
                ),
            ],
        )
        for m in models_to_convert
    )

    # Phase 5 — swap FK columns (drop int column, rename UUID column into its place)
    ops.extend(
        migrations.SeparateDatabaseAndState(
            database_operations=[_rename_uuid_fk(fk["table_name"], f"{fk['fk_name']}_id", f"{fk['fk_name']}_uuid")],
            state_operations=[
                migrations.RemoveField(model_name=fk["model_name"], name=f"{fk['fk_name']}_uuid"),
            ],
        )
        for fk in fks
    )

    # Phase 6 — same for through tables, plus re-add FK and unique constraints
    for tt in through_tables:
        fk_col = tt["fk_column"]
        uuid_column = f"{fk_col}_uuid"
        unique_cols = ", ".join(tt["unique_columns"])
        ops.extend(
            [
                _rename_uuid_fk(tt["through_table"], fk_col, uuid_column),
                migrations.RunSQL(
                    sql=(
                        f"ALTER TABLE {tt['through_table']} "
                        f"ADD CONSTRAINT {tt['through_table']}_{fk_col}_fk "
                        f"FOREIGN KEY ({fk_col}) REFERENCES {tt['related_table']}(id) ON DELETE CASCADE;\n"
                        f"ALTER TABLE {tt['through_table']} "
                        f"ADD CONSTRAINT {tt['through_table']}_unique UNIQUE ({unique_cols});"
                    ),
                    reverse_sql=(
                        f"ALTER TABLE {tt['through_table']} DROP CONSTRAINT IF EXISTS {tt['through_table']}_unique;\n"
                        f"ALTER TABLE {tt['through_table']} DROP CONSTRAINT IF EXISTS {tt['through_table']}_{fk_col}_fk;"
                    ),
                ),
            ]
        )

    return ops


# ---------------------------------------------------------------------------
# SQL helpers
# ---------------------------------------------------------------------------


def _backfill_uuid_fk(table: str, fk_column: str, uuid_column: str, related_table: str) -> migrations.RunSQL:
    """Copy each FK reference from int to UUID, reverse restores int from UUID."""
    return migrations.RunSQL(
        sql=(f"UPDATE {table} t SET {uuid_column} = r.uuid FROM {related_table} r WHERE t.{fk_column} = r.id;"),
        reverse_sql=(f"UPDATE {table} t SET {fk_column} = r.id FROM {related_table} r WHERE t.{uuid_column} = r.uuid;"),
    )


def _promote_uuid_to_pk(table_name: str) -> migrations.RunSQL:
    """Swap the PK from int ``id`` to the pre-populated ``uuid`` column."""
    return migrations.RunSQL(
        sql=f"""
            ALTER TABLE {table_name} DROP CONSTRAINT {table_name}_pkey CASCADE;
            ALTER TABLE {table_name} DROP COLUMN id;
            ALTER TABLE {table_name} RENAME COLUMN uuid TO id;
            ALTER TABLE {table_name} ADD PRIMARY KEY (id);
            DROP SEQUENCE IF EXISTS {table_name}_id_seq;
        """,
        reverse_sql=f"""
            ALTER TABLE {table_name} DROP CONSTRAINT {table_name}_pkey CASCADE;
            ALTER TABLE {table_name} RENAME COLUMN id TO uuid;
            ALTER TABLE {table_name} ADD COLUMN id serial PRIMARY KEY;
        """,
    )


def _rename_uuid_fk(table_name: str, old_column: str, uuid_column: str) -> migrations.RunSQL:
    """Replace an int FK column with the pre-populated UUID FK column."""
    return migrations.RunSQL(
        sql=f"""
            ALTER TABLE {table_name} DROP COLUMN IF EXISTS {old_column};
            ALTER TABLE {table_name} RENAME COLUMN {uuid_column} TO {old_column};
        """,
        reverse_sql=f"""
            ALTER TABLE {table_name} RENAME COLUMN {old_column} TO {uuid_column};
            ALTER TABLE {table_name} ADD COLUMN {old_column} integer;
        """,
    )
