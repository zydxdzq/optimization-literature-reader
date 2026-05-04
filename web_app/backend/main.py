"""FastAPI main application entry point."""

import os
import sys

# Add project root (parent of web_app) to path for importing core modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from models.database import init_db
from api import documents, analysis, llm_config, prompts

# Initialize database
init_db()

# Create FastAPI app
app = FastAPI(
    title="文献阅读智能平台 API",
    description="AI驱动的文献阅读、分析与综述生成平台",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(documents.router)
app.include_router(analysis.router)
app.include_router(llm_config.router)
app.include_router(prompts.router)

# Static files for exports
os.makedirs("data/exports", exist_ok=True)
app.mount("/exports", StaticFiles(directory="data/exports"), name="exports")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "文献阅读智能平台 API",
        "version": "1.0.0",
        "docs_url": "/docs",
        "endpoints": {
            "documents": "/api/documents",
            "analysis": "/api/analysis",
            "chat": "/api/analysis/chat",
            "llm_configs": "/api/llm-configs",
            "prompts": "/api/prompts"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "literature-reading-ai"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
