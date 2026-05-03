"""Pydantic schemas for API request/response validation."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field


class DocumentBase(BaseModel):
    """Base document schema."""
    filename: str
    file_type: str
    file_size: int


class DocumentCreate(DocumentBase):
    """Schema for creating a document."""
    file_path: str
    content_text: Optional[str] = None


class DocumentResponse(DocumentBase):
    """Schema for document response."""
    id: int
    file_path: str
    content_text: Optional[str] = None
    status: str  # pending, processing, completed, error
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DocumentListResponse(BaseModel):
    """Schema for list of documents."""
    documents: List[DocumentResponse]
    total: int


class AnalysisRequest(BaseModel):
    """Schema for document analysis request."""
    document_id: int
    analysis_types: List[str] = Field(
        default=["summary", "methodology", "contributions", "limitations"],
        description="Types of analysis to perform"
    )
    language: str = Field(default="zh", description="Output language: zh or en")


class PaperBasicInfo(BaseModel):
    """Basic information extracted from paper."""
    filename: str
    paper_type: Literal["research", "review", "thesis", "other"]
    citation_format: str
    title: Optional[str] = None
    authors: Optional[List[str]] = None
    year: Optional[int] = None
    venue: Optional[str] = None


class ResearchPaperAnalysis(BaseModel):
    """Complete analysis of a research paper."""
    basic_info: PaperBasicInfo
    abstract_translation: str
    innovations: List[str]
    core_summary: str

    # Core problem definition
    problem_definition: Dict[str, Any] = Field(
        default_factory=dict,
        description="Research problem, constraints, variables, objectives, model"
    )

    # Methodology
    methodology: Dict[str, Any] = Field(
        default_factory=dict,
        description="Algorithm name, category, innovations, technical details, workflow"
    )

    # Experiments
    experiments: Dict[str, Any] = Field(
        default_factory=dict,
        description="Benchmarks, comparison methods, metrics, sensitivity analysis, conclusions"
    )

    # Critical evaluation
    critical_evaluation: Dict[str, Any] = Field(
        default_factory=dict,
        description="Theoretical contributions, limitations, scalability"
    )


class ReviewPaperAnalysis(BaseModel):
    """Complete analysis of a review paper."""
    basic_info: PaperBasicInfo
    abstract_translation: str
    scope: Dict[str, Any] = Field(
        default_factory=dict,
        description="Time span, covered areas, sources, purpose"
    )
    classification: Dict[str, Any] = Field(
        default_factory=dict,
        description="Classification dimensions and summary"
    )
    key_findings: List[str]
    trends: List[str]
    critical_evaluation: Dict[str, Any]
    core_summary: str


class AnalysisResponse(BaseModel):
    """Schema for analysis response."""
    id: int
    document_id: int
    status: str  # processing, completed, error
    paper_type: Optional[str] = None
    analysis_result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class ChatMessage(BaseModel):
    """Schema for chat message."""
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: Optional[datetime] = None


class ChatRequest(BaseModel):
    """Schema for chat request."""
    document_id: int
    question: str
    conversation_history: Optional[List[ChatMessage]] = []
    strictness: float = Field(default=0.8, ge=0.0, le=1.0)
    web_search: bool = Field(default=False)


class ChatResponse(BaseModel):
    """Schema for chat response."""
    answer: str
    references: Optional[List[str]] = []
    citations: Optional[List[Dict[str, str]]] = []
