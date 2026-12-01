"""Parse user-supplied CREATE TABLE statements into a structured schema.

The LLM receives the original DDL. The SLMs (BAM/SAM/LOM) receive the list of
`table`.`column` strings produced by `Schema.to_slm_text()`. That format is copied from the
prototype's prompts and has not been verified against the SLM training data, so keep it isolated
in this one method.
"""

from dataclasses import dataclass, field

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from sql_antacid.exceptions import SchemaParseError


@dataclass(frozen=True)
class Table:
    name: str
    columns: tuple[str, ...]
    primary_key: tuple[str, ...] = ()


@dataclass(frozen=True)
class Schema:
    tables: tuple[Table, ...]
    # "child_table.column" -> "parent_table.column"
    foreign_keys: dict[str, str] = field(default_factory=dict)

    def to_slm_text(self) -> str:
        """Python-list style text of `table`.`column` entries, as used by the SLM prompts."""
        items = [f"`{t.name}`.`{c}`" for t in self.tables for c in t.columns]
        return "[" + ", ".join(f'"{item}"' for item in items) + "]"

    def foreign_keys_text(self) -> str:
        if not self.foreign_keys:
            return "{}"
        return "\n".join(f"{src} -> {dst}" for src, dst in self.foreign_keys.items())


def parse_ddl(ddl: str, dialect: str = "sqlite") -> Schema:
    """Parse CREATE TABLE statements. Other statements are ignored."""
    try:
        statements = sqlglot.parse(ddl, read=dialect)
    except SqlglotError as e:
        raise SchemaParseError(f"Could not parse schema: {e}") from e

    tables: list[Table] = []
    foreign_keys: dict[str, str] = {}

    for stmt in statements:
        if not isinstance(stmt, exp.Create) or str(stmt.args.get("kind", "")).upper() != "TABLE":
            continue
        node = stmt.this
        if not isinstance(node, exp.Schema):
            continue

        table_name = node.this.name
        columns: list[str] = []
        primary_key: list[str] = []

        for item in node.expressions:
            if isinstance(item, exp.ColumnDef):
                columns.append(item.name)
                for constraint in item.args.get("constraints") or []:
                    kind = constraint.args.get("kind")
                    if isinstance(kind, exp.PrimaryKeyColumnConstraint):
                        primary_key.append(item.name)
                    elif isinstance(kind, exp.Reference):
                        _add_fks(foreign_keys, table_name, [item.name], kind)
            elif isinstance(item, exp.PrimaryKey):
                primary_key.extend(_names(item.expressions))
            elif isinstance(item, exp.ForeignKey):
                reference = item.args.get("reference")
                if isinstance(reference, exp.Reference):
                    _add_fks(foreign_keys, table_name, _names(item.expressions), reference)

        tables.append(Table(table_name, tuple(columns), tuple(primary_key)))

    if not tables:
        raise SchemaParseError("No CREATE TABLE statement found in the schema.")
    return Schema(tuple(tables), foreign_keys)


def _names(nodes: list[exp.Expression]) -> list[str]:
    return [n.this.name if isinstance(n, exp.Ordered) else n.name for n in nodes]


def _add_fks(
    out: dict[str, str], table: str, local_cols: list[str], reference: exp.Reference
) -> None:
    target = reference.this
    if not isinstance(target, exp.Schema):
        return
    parent = target.this.name
    for local, remote in zip(local_cols, _names(target.expressions), strict=False):
        out[f"{table}.{local}"] = f"{parent}.{remote}"
