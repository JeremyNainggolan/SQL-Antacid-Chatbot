from sql_antacid.text import extract_fenced, extract_sql


def test_extract_fenced_tagged():
    assert extract_fenced("x\n```SR\ndf = 1\n```\ny", "SR") == "df = 1"


def test_extract_fenced_unterminated():
    assert extract_fenced("```SR\ndf = 1", "SR") == "df = 1"


def test_extract_fenced_untagged_with_tag_prefix():
    assert extract_fenced("```\nSR\ndf = 1\n```", "SR") == "df = 1"


def test_extract_fenced_no_fence_returns_text():
    assert extract_fenced("  df = 1 ", "SR") == "df = 1"


def test_extract_sql_variants():
    assert extract_sql("```sql\nSELECT 1\n```") == "SELECT 1"
    assert extract_sql("```sqlite\nSELECT 1\n```") == "SELECT 1"
    assert extract_sql("```\nSELECT 1\n```") == "SELECT 1"
    assert extract_sql("SELECT 1") == "SELECT 1"
    assert extract_sql("```sql\nSELECT 1") == "SELECT 1"
