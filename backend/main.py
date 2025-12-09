import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from typing import List, Optional
import asyncio
from bookwyrm.models import TextSpan

try:
    # Try absolute imports (when running from project root)
    from backend.models import (
        UploadResponse,
        DocumentListResponse,
        DocumentMetadata,
        QueryRequest,
        QueryResponse,
        AnswerResult,
        CitationInfo
    )
    from backend.storage_service import StorageService
    from backend.bookwyrm_service import BookWyrmService
except ImportError:
    # Fall back to relative imports (when running from backend directory)
    from models import (
        UploadResponse,
        DocumentListResponse,
        DocumentMetadata,
        QueryRequest,
        QueryResponse,
        AnswerResult,
        CitationInfo
    )
    from storage_service import StorageService
    from bookwyrm_service import BookWyrmService

# Load environment variables from project root
import os
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env_path = os.path.join(project_root, '.env')
load_dotenv(dotenv_path=env_path)

# Debug: Check if API key is loaded
api_key = os.getenv("BOOKWYRM_API_KEY")
if api_key:
    print(f"BookWyrm API key loaded (length: {len(api_key)})")
else:
    print("WARNING: BOOKWYRM_API_KEY not found in environment")

# Initialize FastAPI app
app = FastAPI(title="BookWyrm Research Library API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services - use absolute path to project root data directory
# (project_root already defined above for .env loading)
data_dir = os.path.join(project_root, "data")
storage_service = StorageService(data_dir=data_dir)

# Initialize BookWyrm service with error handling
try:
    bookwyrm_service = BookWyrmService()
    print("BookWyrm service initialized successfully")
except ValueError as e:
    print(f"Warning: BookWyrm service initialization failed: {e}")
    print("Make sure BOOKWYRM_API_KEY is set in .env file")
    bookwyrm_service = None

# Mount static files for frontend assets
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


@app.get("/")
async def root():
    """Root endpoint - serve frontend"""
    frontend_path = os.path.join(frontend_dir, "index.html")
    return FileResponse(frontend_path)


@app.get("/api/health")
async def health():
    """Health check endpoint"""
    return {"status": "ok"}


@app.post("/api/upload", response_model=UploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    """
    Upload a PDF file, extract text, process to phrases, summarize, and save locally
    
    Pipeline:
    1. PDF Extraction → Raw Text
    2. Text Processing → Phrasal Text
    3. General Summarization → Document metadata
    4. Save phrases and metadata
    
    Args:
        file: PDF file to upload
        
    Returns:
        Upload response with document ID and phrase count
    """
    # Validate file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    try:
        # Check if BookWyrm service is initialized
        if bookwyrm_service is None:
            raise HTTPException(
                status_code=500, 
                detail="BookWyrm service not initialized. Check BOOKWYRM_API_KEY in .env file"
            )
        
        # Read file content
        pdf_bytes = await file.read()
        
        if len(pdf_bytes) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        
        # Generate document ID
        document_id = storage_service.generate_document_id()
        
        # Step 1: Extract text from PDF using BookWyrm
        print(f"[Step 1] Extracting text from PDF: {file.filename} ({len(pdf_bytes)} bytes)")
        extracted_text = await bookwyrm_service.extract_pdf_text(pdf_bytes)
        print(f"Extracted {len(extracted_text)} characters of text")
        
        if not extracted_text or len(extracted_text.strip()) == 0:
            raise HTTPException(
                status_code=400, 
                detail="Failed to extract text from PDF. The PDF may be empty or corrupted."
            )
        
        # Step 2: Process text to phrases using BookWyrm Text Processing
        print(f"[Step 2] Processing text to phrases...")
        phrases = await bookwyrm_service.process_text_to_phrases(extracted_text)
        print(f"Processed {len(phrases)} phrases")
        
        if not phrases or len(phrases) == 0:
            raise HTTPException(
                status_code=400,
                detail="Failed to process text into phrases."
            )
        
        # Step 3: Summarize phrases using BookWyrm General Summarization
        print(f"[Step 3] Summarizing phrases...")
        # Convert TextSpanResult to TextSpan for summarization API
        phrase_spans = [
            TextSpan(
                text=phrase.text,
                start_char=phrase.start_char,
                end_char=phrase.end_char
            ) for phrase in phrases
        ]
        summary = await bookwyrm_service.summarize_phrases(phrase_spans)
        print(f"Generated summary ({len(summary)} characters)")
        
        # Step 4: Extract title and date from summary (simple extraction or use defaults)
        # For now, use filename as title and current date
        # In the future, could parse summary for title/date
        title = file.filename.replace('.pdf', '').replace('_', ' ').title()
        date = None  # Could extract from summary if available
        
        # Step 4: Save phrases
        print(f"[Step 4] Saving phrases...")
        phrase_count = storage_service.save_phrases(document_id=document_id, phrases=phrases)
        
        # Step 5: Save document metadata with summary
        print(f"[Step 5] Saving document metadata...")
        storage_service.save_document_metadata(
            document_id=document_id,
            filename=file.filename,
            summary=summary,
            title=title,
            date=date,
            phrase_count=phrase_count
        )
        
        return UploadResponse(
            document_id=document_id,
            filename=file.filename,
            phrase_count=phrase_count,
            message=f"Successfully uploaded and processed {file.filename}"
        )
    
    except ValueError as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"BookWyrm API error: {str(e)}\n{error_details}")
        raise HTTPException(status_code=500, detail=f"BookWyrm API error: {str(e)}")
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"Error processing PDF: {str(e)}\n{error_details}")
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")


@app.get("/api/documents", response_model=DocumentListResponse)
async def get_documents():
    """
    Get list of all uploaded documents
    
    Returns:
        List of document metadata
    """
    try:
        documents_data = storage_service.get_all_documents()
        documents = [
            DocumentMetadata(**doc) for doc in documents_data
        ]
        return DocumentListResponse(documents=documents)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving documents: {str(e)}")


@app.post("/api/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """
    Query selected documents with questions using BookWyrm citation API
    
    Uses saved phrases instead of chunks for citation queries.
    
    Args:
        request: Query request with document IDs and questions
        
    Returns:
        Query response with answers, reasoning, and citations
    """
    if not request.document_ids:
        raise HTTPException(status_code=400, detail="At least one document must be selected")
    
    if not request.questions:
        raise HTTPException(status_code=400, detail="At least one question must be provided")
    
    try:
        results = []
        
        # Process each question
        for question in request.questions:
            all_phrases = []
            document_info = {}  # Map to track which phrases belong to which document
            
            # Load phrases from all selected documents
            for doc_id in request.document_ids:
                metadata = storage_service.get_document_metadata(doc_id)
                if not metadata:
                    continue
                
                phrases = storage_service.load_phrases(doc_id)
                if phrases:
                    # Convert TextSpanResult to TextSpan for citation API
                    phrase_spans = [
                        TextSpan(
                            text=phrase.text,
                            start_char=phrase.start_char,
                            end_char=phrase.end_char
                        ) for phrase in phrases
                    ]
                    all_phrases.extend(phrase_spans)
                    # Track document info for citations
                    for i in range(len(all_phrases) - len(phrase_spans), len(all_phrases)):
                        document_info[i] = {
                            'id': doc_id,
                            'name': metadata['filename']
                        }
            
            if not all_phrases:
                results.append(AnswerResult(
                    question=question,
                    answer="No valid documents found or documents contain no phrases.",
                    reasoning=None,
                    citations=[]
                ))
                continue
            
            # Get citations for this question using phrases
            # For multi-document queries, we'll query all phrases together
            # and BookWyrm will handle the citation tracking
            answer_data = await bookwyrm_service.get_citations(
                phrases=all_phrases,
                question=question,
                document_id=request.document_ids[0] if len(request.document_ids) == 1 else "multiple",
                document_name=", ".join([
                    storage_service.get_document_metadata(doc_id)['filename']
                    for doc_id in request.document_ids
                    if storage_service.get_document_metadata(doc_id)
                ])
            )
            
            # Convert citations to CitationInfo objects
            citations = [
                CitationInfo(**citation) for citation in answer_data['citations']
            ]
            
            results.append(AnswerResult(
                question=question,
                answer=answer_data['answer'],
                reasoning=answer_data.get('reasoning'),
                citations=citations
            ))
        
        return QueryResponse(results=results)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error querying documents: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

