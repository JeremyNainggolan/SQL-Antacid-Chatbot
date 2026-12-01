import pytest

from sql_antacid.exceptions import SchemaParseError
from sql_antacid.schema import parse_ddl


def test_parses_tables_columns_and_keys(ddl):
    schema = parse_ddl(ddl)
    assert [t.name for t in schema.tables] == ["stores", "sales"]
    assert schema.tables[0].columns == ("id", "name", "open_year")
    assert schema.tables[0].primary_key == ("id",)
    assert schema.tables[1].primary_key == ("id",)
    assert schema.foreign_keys == {"sales.store_id": "stores.id"}


def test_table_level_foreign_key():
    schema = parse_ddl(
        "CREATE TABLE a (id INT); CREATE TABLE b (a_id INT, FOREIGN KEY (a_id) REFERENCES a(id));"
    )
    assert schema.foreign_keys == {"b.a_id": "a.id"}


def test_to_slm_text(ddl):
    text = parse_ddl(ddl).to_slm_text()
    assert text.startswith('["`stores`.`id`", "`stores`.`name`"')
    assert text.endswith('"`sales`.`amount`"]')


def test_foreign_keys_text_empty():
    assert parse_ddl("CREATE TABLE a (id INT);").foreign_keys_text() == "{}"


def test_no_create_table_raises():
    with pytest.raises(SchemaParseError):
        parse_ddl("SELECT 1;")
