from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class DocumentMetadata(BaseModel):
    """Metadata for an uploaded document"""
    document_id: str
    filename: str
    upload_date: str
    phrase_count: Optional[int] = None  # Optional for backward compatibility
    summary: Optional[str] = None
    title: Optional[str] = None
    date: Optional[str] = None
    # Keep chunk_count for backward compatibility (optional)
    chunk_count: Optional[int] = None


class DocumentListResponse(BaseModel):
    """Response containing list of documents"""
    documents: List[DocumentMetadata]


class UploadResponse(BaseModel):
    """Response after successful PDF upload"""
    document_id: str
    filename: str
    phrase_count: int
    message: str


class QueryRequest(BaseModel):
    """Request for querying documents"""
    document_ids: List[str]
    questions: List[str]


class CitationInfo(BaseModel):
    """Information about a citation"""
    text: str
    start_char: int
    end_char: int
    document_id: str
    document_name: str


class AnswerResult(BaseModel):
    """Result for a single question"""
    question: str
    answer: str
    reasoning: Optional[str] = None
    citations: List[CitationInfo] = []


class QueryResponse(BaseModel):
    """Response containing query results"""
    results: List[AnswerResult]

