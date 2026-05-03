"""Document management API routes."""

import os
import shutil
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

import sys
import os
# Add project root (web_app's parent) to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

from models.database import get_db, Document
from models.schemas import DocumentResponse, DocumentListResponse
from core.documents import DocumentReader

router = APIRouter(prefix="/api/documents", tags=["documents"])

# Upload directory
UPLOAD_DIR = "data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def get_file_type(filename: str) -> str:
    """Get file type from extension."""
    ext = filename.lower().split('.')[-1] if '.' in filename else ''
    type_map = {
        'pdf': 'application/pdf',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'doc': 'application/msword',
        'txt': 'text/plain',
        'md': 'text/markdown'
    }
    return type_map.get(ext, 'application/octet-stream')


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload a document (PDF, DOCX, TXT, MD).

    The document will be saved and its content extracted for analysis.
    """
    # Validate file type
    allowed_extensions = {'.pdf', '.docx', '.doc', '.txt', '.md'}
    file_ext = os.path.splitext(file.filename)[1].lower()

    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(allowed_extensions)}"
        )

    # Generate unique filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_filename = f"{timestamp}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, safe_filename)

    try:
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Extract content
        reader = DocumentReader()
        doc_data = reader.read_document(file_path)

        # Create database record
        document = Document(
            filename=file.filename,
            file_path=file_path,
            file_type=get_file_type(file.filename),
            file_size=os.path.getsize(file_path),
            content_text=doc_data.get("content", "") if "error" not in doc_data else None,
            status="completed" if "error" not in doc_data else "error",
            error_message=doc_data.get("error") if "error" in doc_data else None
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        return DocumentResponse(
            id=document.id,
            filename=document.filename,
            file_type=document.file_type,
            file_size=document.file_size,
            file_path=document.file_path,
            content_text=document.content_text,
            status=document.status,
            created_at=document.created_at,
            updated_at=document.updated_at
        )

    except Exception as e:
        # Clean up saved file if error
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all uploaded documents with pagination."""
    documents = db.query(Document).order_by(
        Document.created_at.desc()
    ).offset(skip).limit(limit).all()

    total = db.query(Document).count()

    return DocumentListResponse(
        documents=[
            DocumentResponse(
                id=d.id,
                filename=d.filename,
                file_type=d.file_type,
                file_size=d.file_size,
                file_path=d.file_path,
                content_text=d.content_text,
                status=d.status,
                created_at=d.created_at,
                updated_at=d.updated_at
            )
            for d in documents
        ],
        total=total
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Get a specific document by ID."""
    document = db.query(Document).filter(Document.id == document_id).first()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    return DocumentResponse(
        id=document.id,
        filename=document.filename,
        file_type=document.file_type,
        file_size=document.file_size,
        file_path=document.file_path,
        content_text=document.content_text,
        status=document.status,
        created_at=document.created_at,
        updated_at=document.updated_at
    )


@router.get("/{document_id}/preview")
async def preview_document(
    document_id: int,
    max_length: int = 3000,
    db: Session = Depends(get_db)
):
    """Get a preview of document content (first N characters)."""
    document = db.query(Document).filter(Document.id == document_id).first()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    content = document.content_text or ""

    return {
        "document_id": document_id,
        "filename": document.filename,
        "preview_length": min(len(content), max_length),
        "total_length": len(content),
        "content": content[:max_length] + ("..." if len(content) > max_length else "")
    }


@router.delete("/{document_id}")
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Delete a document and its associated data."""
    document = db.query(Document).filter(Document.id == document_id).first()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        # Delete file
        if os.path.exists(document.file_path):
            os.remove(document.file_path)

        # Delete database record (cascades to analyses and chat sessions)
        db.delete(document)
        db.commit()

        return {"message": "Document deleted successfully"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")


@router.post("/{document_id}/re-extract")
async def reextract_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """Re-extract content from a document file."""
    document = db.query(Document).filter(Document.id == document_id).first()

    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    try:
        reader = DocumentReader()
        doc_data = reader.read_document(document.file_path)

        if "error" not in doc_data:
            document.content_text = doc_data.get("content", "")
            document.status = "completed"
            document.error_message = None
        else:
            document.status = "error"
            document.error_message = doc_data.get("error")

        db.commit()

        return {
            "message": "Re-extraction completed",
            "status": document.status,
            "content_length": len(document.content_text or "")
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Re-extraction failed: {str(e)}")
