import pytest

from sql_antacid.pipeline import SqlAntacidPipeline
from sql_antacid.slm.models import BAM, LOM, SAM

DDL = """
CREATE TABLE stores (id INTEGER PRIMARY KEY, name TEXT, open_year INTEGER);
CREATE TABLE sales (
    id INTEGER,
    store_id INTEGER REFERENCES stores(id),
    amount REAL,
    PRIMARY KEY (id)
);
"""


class FakeLLM:
    def __init__(self, replies: list[str]) -> None:
        self.replies = list(replies)
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.replies.pop(0)


class FakeRunner:
    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.reply


@pytest.fixture
def ddl() -> str:
    return DDL


@pytest.fixture
def llm() -> FakeLLM:
    return FakeLLM(
        ["```sql\nSELECT * FROM stores\n```", "```sql\nSELECT COUNT(*) FROM stores\n```"]
    )


@pytest.fixture
def pipeline(llm: FakeLLM) -> SqlAntacidPipeline:
    return SqlAntacidPipeline(
        llm=llm,
        bam=BAM(FakeRunner("```SR\nres = df.select(stores.id)\n```")),
        sam=SAM(FakeRunner("```SR\nres = df.select(stores.name)\n```")),
        lom=LOM(FakeRunner("```SR\nres = df.count()\n```")),
    )
