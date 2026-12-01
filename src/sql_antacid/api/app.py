"""FastAPI service. Run with: uvicorn sql_antacid.api.app:create_app --factory"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from sql_antacid.config import get_settings
from sql_antacid.exceptions import GenerationError, SchemaParseError
from sql_antacid.pipeline import SqlAntacidPipeline

logger = logging.getLogger(__name__)


class SQLRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    question: str = Field(min_length=1)
    evidence: str = ""
    ddl: str = Field(alias="schema", min_length=1, description="CREATE TABLE statements")


class SQLResponse(BaseModel):
    final_sql: str
    debug: dict | None = None


def create_app(pipeline: SqlAntacidPipeline | None = None) -> FastAPI:
    """Create the app. Pass a pipeline in tests; otherwise models load at startup."""
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if pipeline is not None:
            app.state.pipeline = pipeline
        else:
            from sql_antacid.factory import build_pipeline

            logger.info("Loading models (this may take a while)")
            app.state.pipeline = build_pipeline(settings)
            logger.info("Models loaded")
        yield

    app = FastAPI(title="SQL Antacid", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "healthy"}

    @app.post("/generate-sql", response_model=SQLResponse)
    def generate_sql(request: SQLRequest, http: Request, debug: bool = False) -> SQLResponse:
        try:
            result = http.app.state.pipeline.run(
                question=request.question, evidence=request.evidence, ddl=request.ddl
            )
        except SchemaParseError as e:
            raise HTTPException(status_code=422, detail=str(e)) from e
        except GenerationError as e:
            logger.exception("Generation failed")
            raise HTTPException(status_code=502, detail=str(e)) from e
        return SQLResponse(final_sql=result.final_sql, debug=asdict(result) if debug else None)

    return app
