"""Analysis API routes for single document deep reading."""

import os
import shutil
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from models.database import get_db, Document, Analysis, ChatSession, ChatMessage
from models.schemas import (
    AnalysisRequest, AnalysisResponse, ResearchPaperAnalysis,
    ChatRequest, ChatResponse, ChatMessage as ChatMessageSchema
)

router = APIRouter(prefix="/api/analysis", tags=["analysis"])

# Ensure upload directory exists
UPLOAD_DIR = "data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/single/{document_id}", response_model=AnalysisResponse)
async def analyze_single_document(
    document_id: int,
    request: AnalysisRequest,
    db: Session = Depends(get_db)
):
    """
    Perform deep analysis on a single document.

    This endpoint analyzes a research paper and extracts:
    - Basic information (title, authors, citation)
    - Abstract translation
    - Research innovations and contributions
    - Problem definition and methodology
    - Experimental results
    - Critical evaluation
    """
    # Get document from database
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # Create analysis record
    analysis = Analysis(
        document_id=document_id,
        status="processing"
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    try:
        # Perform analysis with database session
        from services.analysis_service import AnalysisService
        service = AnalysisService(db)
        result = service.analyze_document(
            document.file_path,
            analysis_types=request.analysis_types
        )

        # Update analysis record
        analysis.status = result.get("status", "error")
        analysis.paper_type = result.get("paper_type")
        analysis.analysis_result = result.get("analysis_result")
        analysis.error_message = result.get("error_message")
        analysis.completed_at = datetime.now()

        db.commit()
        db.refresh(analysis)

        return AnalysisResponse(
            id=analysis.id,
            document_id=analysis.document_id,
            status=analysis.status,
            paper_type=analysis.paper_type,
            analysis_result=analysis.analysis_result,
            error_message=analysis.error_message,
            created_at=analysis.created_at,
            completed_at=analysis.completed_at
        )

    except Exception as e:
        analysis.status = "error"
        analysis.error_message = str(e)
        db.commit()

        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.get("/single/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis_result(
    analysis_id: int,
    db: Session = Depends(get_db)
):
    """Get analysis result by ID."""
    analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    return AnalysisResponse(
        id=analysis.id,
        document_id=analysis.document_id,
        status=analysis.status,
        paper_type=analysis.paper_type,
        analysis_result=analysis.analysis_result,
        error_message=analysis.error_message,
        created_at=analysis.created_at,
        completed_at=analysis.completed_at
    )


@router.get("/document/{document_id}/latest")
async def get_latest_analysis(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Get latest analysis for a document."""
    analysis = db.query(Analysis).filter(
        Analysis.document_id == document_id
    ).order_by(Analysis.created_at.desc()).first()

    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis found for this document")

    return AnalysisResponse(
        id=analysis.id,
        document_id=analysis.document_id,
        status=analysis.status,
        paper_type=analysis.paper_type,
        analysis_result=analysis.analysis_result,
        error_message=analysis.error_message,
        created_at=analysis.created_at,
        completed_at=analysis.completed_at
    )


@router.post("/chat/document/{document_id}", response_model=ChatResponse)
async def chat_with_document(
    document_id: int,
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Chat with a specific document by asking questions.

    The AI will answer based on the document content with optional
    conversation history for follow-up questions.
    """
    # Get document
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    if not document.content_text:
        raise HTTPException(status_code=400, detail="Document content not extracted")

    # Get or create chat session
    session = db.query(ChatSession).filter(
        ChatSession.document_id == document_id
    ).order_by(ChatSession.created_at.desc()).first()

    if not session:
        session = ChatSession(
            document_id=document_id,
            session_name=f"Chat {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )
        db.add(session)
        db.commit()
        db.refresh(session)

    # Save user message
    user_message = ChatMessage(
        session_id=session.id,
        role="user",
        content=request.question
    )
    db.add(user_message)

    # Get conversation history
    history_messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session.id
    ).order_by(ChatMessage.created_at.desc()).limit(10).all()

    conversation_history = [
        {"role": msg.role, "content": msg.content}
        for msg in reversed(history_messages)
    ]

    # Call analysis service for chat
    from services.analysis_service import AnalysisService
    service = AnalysisService(db)
    result = service.chat_with_document(
        document_content=document.content_text,
        question=request.question,
        conversation_history=conversation_history,
        strictness=request.strictness
    )

    # Save assistant message
    assistant_message = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=result["answer"],
        references=result.get("references")
    )
    db.add(assistant_message)
    db.commit()

    return ChatResponse(
        answer=result["answer"],
        references=result.get("references", []),
        citations=[]
    )


@router.get("/chat/sessions/{document_id}")
async def get_chat_sessions(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Get all chat sessions for a document."""
    sessions = db.query(ChatSession).filter(
        ChatSession.document_id == document_id
    ).order_by(ChatSession.updated_at.desc()).all()

    return [
        {
            "id": s.id,
            "session_name": s.session_name,
            "created_at": s.created_at,
            "updated_at": s.updated_at
        }
        for s in sessions
    ]


@router.get("/chat/session/{session_id}/messages")
async def get_chat_messages(
    session_id: int,
    db: Session = Depends(get_db)
):
    """Get all messages in a chat session."""
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at.asc()).all()

    return [
        ChatMessageSchema(
            role=msg.role,
            content=msg.content,
            timestamp=msg.created_at
        )
        for msg in messages
    ]
