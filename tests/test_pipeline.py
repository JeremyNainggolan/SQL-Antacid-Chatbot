from fastapi.testclient import TestClient

from sql_antacid.api.app import create_app
from sql_antacid.exceptions import GenerationError


def test_pipeline_runs_all_stages(pipeline, llm, ddl):
    result = pipeline.run(question="How many stores?", evidence="", ddl=ddl)

    assert result.initial_sql == "SELECT * FROM stores"
    assert result.sr_final == "res = df.count()"
    assert result.final_sql == "SELECT COUNT(*) FROM stores"
    assert len(llm.prompts) == 2
    assert "res = df.count()" in llm.prompts[1]  # final prompt carries the repaired SR
    assert "sales.store_id -> stores.id" in llm.prompts[1]


def test_api_generate_sql(pipeline, ddl):
    with TestClient(create_app(pipeline)) as client:
        assert client.get("/health").json() == {"status": "healthy"}
        response = client.post(
            "/generate-sql?debug=true",
            json={"question": "How many stores?", "schema": ddl},
        )
    body = response.json()
    assert response.status_code == 200
    assert body["final_sql"] == "SELECT COUNT(*) FROM stores"
    assert body["debug"]["sr_masked"]


def test_api_bad_schema_is_422(pipeline):
    with TestClient(create_app(pipeline)) as client:
        response = client.post("/generate-sql", json={"question": "q", "schema": "SELECT 1"})
    assert response.status_code == 422


def test_api_generation_error_is_502(pipeline, llm, ddl):
    def boom(_: str) -> str:
        raise GenerationError("down")

    llm.generate = boom
    with TestClient(create_app(pipeline)) as client:
        response = client.post("/generate-sql", json={"question": "q", "schema": ddl})
    assert response.status_code == 502
