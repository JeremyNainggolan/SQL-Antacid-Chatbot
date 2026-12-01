"""Typed errors raised by the pipeline."""


class SqlAntacidError(Exception):
    """Base class for all SQL Antacid errors."""


class SchemaParseError(SqlAntacidError):
    """The user-supplied CREATE TABLE statements could not be parsed."""


class ModelLoadError(SqlAntacidError):
    """A model (SLM, embedder, vector store) failed to load."""


class GenerationError(SqlAntacidError):
    """A model call failed or returned unusable output."""
