"""Pydantic models for API requests and responses."""

from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, Literal
from enum import Enum


class OutputFormat(str, Enum):
    """Supported output formats."""

    MERMAID = "mermaid"
    LUCID = "lucid"
    PLANTUML = "plantuml"


class AnalyzeRequest(BaseModel):
    """Request to analyze a repository."""

    repo_url: str
    output_format: OutputFormat = OutputFormat.MERMAID
    branch: Optional[str] = None
    include_dependencies: bool = True


class RepositoryInfo(BaseModel):
    """Information about the analyzed repository."""

    url: str
    branch: str
    total_files: int
    analyzed_files: int
    languages: dict[str, int]


class Component(BaseModel):
    """A component in the architecture."""

    name: str
    type: str
    layer: Optional[str] = None
    description: Optional[str] = None
    tech_stack: Optional[list[str]] = None
    responsibilities: Optional[list[str]] = None


class Relationship(BaseModel):
    """A relationship between components."""

    from_: str = Field(alias='from')
    to: str
    type: str
    description: Optional[str] = None

    model_config = {
        "populate_by_name": True
    }


class AnalysisResult(BaseModel):
    """Result of code analysis."""

    repository: RepositoryInfo
    architecture_summary: str
    components: list[Component]
    relationships: list[Relationship]


class DiagramOutput(BaseModel):
    """Generated diagram output."""

    format: OutputFormat
    content: str
    raw_url: Optional[str] = None


class AnalyzeResponse(BaseModel):
    """Response from analyze endpoint."""

    success: bool
    repository: RepositoryInfo
    analysis: AnalysisResult
    diagram: DiagramOutput
    message: Optional[str] = None
