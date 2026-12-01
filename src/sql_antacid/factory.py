"""Builds a real pipeline (loads models) from settings."""

from sql_antacid.config import Settings
from sql_antacid.llm.gemini import GeminiClient
from sql_antacid.pipeline import SqlAntacidPipeline
from sql_antacid.prompts.llm import system_prompt
from sql_antacid.rag.base import Retriever
from sql_antacid.slm import BAM, LOM, SAM, HFRunner


def build_pipeline(settings: Settings) -> SqlAntacidPipeline:
    def runner(model: str) -> HFRunner:
        return HFRunner(model, settings.slm_device, settings.slm_max_new_tokens)

    retriever: Retriever | None = None
    if settings.rag_enabled:
        from sql_antacid.rag.chroma import ChromaRetriever

        retriever = ChromaRetriever(
            embed_model=settings.embed_model,
            db_path=settings.vector_db_path,
            collection=settings.vector_collection,
            top_k=settings.rag_top_k,
        )

    return SqlAntacidPipeline(
        llm=GeminiClient(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
            system_prompt=system_prompt(settings.sql_dialect),
        ),
        bam=BAM(runner(settings.bam_model)),
        sam=SAM(runner(settings.sam_model)),
        lom=LOM(runner(settings.lom_model)),
        retriever=retriever,
        dialect=settings.sql_dialect,
    )
