"""
Minimal SQLite backend used ONLY for quick local runs / screenshots.

It subclasses Django's built-in sqlite3 backend and:
  * silently skips PostgreSQL-only BRIN indexes,
  * maps PostgreSQL range column types to plain text columns.

Production should always use PostgreSQL (DB_ENGINE=django.db.backends.postgresql).
"""
from django.db.backends.sqlite3 import base as sqlite_base
from django.contrib.postgres import fields as pg_fields
from django.contrib.postgres.indexes import BrinIndex


# Range fields emit PostgreSQL cast placeholders ("%s::tstzrange") that SQLite
# cannot parse. Swap them for a plain placeholder on this backend only.
def _plain_placeholder(self, value, compiler, connection):
    return '%s'


pg_fields.RangeField.get_placeholder = _plain_placeholder


class SchemaEditor(sqlite_base.DatabaseSchemaEditor):
    def _model_indexes_sql(self, model):
        # Drop PostgreSQL-only BRIN indexes (they use "WITH (pages_per_range=…)"
        # syntax SQLite cannot parse). Everything else stays.
        model._meta.indexes = [i for i in model._meta.indexes
                               if not isinstance(i, BrinIndex)]
        return super()._model_indexes_sql(model)

    def add_index(self, model, index):
        if isinstance(index, BrinIndex):
            return  # BRIN indexes are PostgreSQL-only; skip on SQLite
        super().add_index(model, index)

    def remove_index(self, model, index):
        if isinstance(index, BrinIndex):
            return
        super().remove_index(model, index)


class DatabaseWrapper(sqlite_base.DatabaseWrapper):
    SchemaEditorClass = SchemaEditor

    # PostgreSQL range types -> plain text columns on SQLite
    data_types = {
        **sqlite_base.DatabaseWrapper.data_types,
        'tstzrange': 'text',
        'tsrange': 'text',
        'daterange': 'text',
        'numrange': 'text',
        'int4range': 'text',
        'int8range': 'text',
    }
