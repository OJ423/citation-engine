import os
import pickle
import json
import uuid
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path
from bookwyrm.models import TextSpanResult, TextSpan


class StorageService:
    """Service for managing document phrases and metadata storage"""
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        # Keep chunks_dir name for backward compatibility, but it will store phrases
        self.chunks_dir = self.data_dir / "chunks"
        self.metadata_file = self.data_dir / "metadata.json"
        
        # Create directories if they don't exist
        self.chunks_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize metadata file if it doesn't exist
        if not self.metadata_file.exists():
            self._save_metadata({})
    
    def _load_metadata(self) -> Dict:
        """Load metadata from JSON file"""
        try:
            with open(self.metadata_file, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
    
    def _save_metadata(self, metadata: Dict):
        """Save metadata to JSON file"""
        with open(self.metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
    
    def save_phrases(self, document_id: str, phrases: List[TextSpanResult]) -> int:
        """
        Save phrases to pickle file
        
        Args:
            document_id: Unique identifier for the document
            phrases: List of TextSpanResult objects to save
            
        Returns:
            Number of phrases saved
        """
        # Save phrases as pickle file
        phrase_file = self.chunks_dir / f"{document_id}.pkl"
        with open(phrase_file, 'wb') as f:
            pickle.dump(phrases, f)
        
        return len(phrases)
    
    def load_phrases(self, document_id: str) -> Optional[List[TextSpanResult]]:
        """
        Load phrases from pickle file
        
        Args:
            document_id: Unique identifier for the document
            
        Returns:
            List of TextSpanResult objects or None if not found
        """
        phrase_file = self.chunks_dir / f"{document_id}.pkl"
        if not phrase_file.exists():
            return None
        
        try:
            with open(phrase_file, 'rb') as f:
                return pickle.load(f)
        except Exception as e:
            raise Exception(f"Error loading phrases for document {document_id}: {str(e)}")
    
    def save_document_metadata(
        self, 
        document_id: str, 
        filename: str, 
        summary: str,
        title: Optional[str] = None,
        date: Optional[str] = None,
        phrase_count: int = 0
    ) -> None:
        """
        Save document metadata including summary, title, date, and phrase count
        
        Args:
            document_id: Unique identifier for the document
            filename: Original filename
            summary: Document summary from BookWyrm summarization
            title: Document title (extracted from summary or filename)
            date: Document date (extracted from summary or upload date)
            phrase_count: Number of phrases in the document
        """
        metadata = self._load_metadata()
        metadata[document_id] = {
            "document_id": document_id,
            "filename": filename,
            "upload_date": datetime.now().isoformat(),
            "summary": summary,
            "title": title or filename,  # Use filename as fallback for title
            "date": date or datetime.now().strftime("%Y-%m-%d"),  # Use current date as fallback
            "phrase_count": phrase_count
        }
        self._save_metadata(metadata)
    
    # Keep old methods for backward compatibility
    def save_chunks(self, document_id: str, filename: str, chunks: List[str]) -> int:
        """
        DEPRECATED: Use save_phrases() instead. Kept for backward compatibility.
        """
        chunk_file = self.chunks_dir / f"{document_id}.pkl"
        with open(chunk_file, 'wb') as f:
            pickle.dump(chunks, f)
        
        metadata = self._load_metadata()
        metadata[document_id] = {
            "document_id": document_id,
            "filename": filename,
            "upload_date": datetime.now().isoformat(),
            "chunk_count": len(chunks)
        }
        self._save_metadata(metadata)
        
        return len(chunks)
    
    def load_chunks(self, document_id: str) -> Optional[List[str]]:
        """
        DEPRECATED: Use load_phrases() instead. Kept for backward compatibility.
        """
        chunk_file = self.chunks_dir / f"{document_id}.pkl"
        if not chunk_file.exists():
            return None
        
        try:
            with open(chunk_file, 'rb') as f:
                return pickle.load(f)
        except Exception as e:
            raise Exception(f"Error loading chunks for document {document_id}: {str(e)}")
    
    def get_all_documents(self) -> List[Dict]:
        """
        Get metadata for all documents
        
        Returns:
            List of document metadata dictionaries
        """
        metadata = self._load_metadata()
        return list(metadata.values())
    
    def get_document_metadata(self, document_id: str) -> Optional[Dict]:
        """
        Get metadata for a specific document
        
        Args:
            document_id: Unique identifier for the document
            
        Returns:
            Document metadata dictionary or None if not found
        """
        metadata = self._load_metadata()
        return metadata.get(document_id)
    
    def delete_document(self, document_id: str) -> bool:
        """
        Delete a document and its phrases
        
        Args:
            document_id: Unique identifier for the document
            
        Returns:
            True if deleted, False if not found
        """
        # Remove phrase file
        phrase_file = self.chunks_dir / f"{document_id}.pkl"
        if phrase_file.exists():
            phrase_file.unlink()
        
        # Remove from metadata
        metadata = self._load_metadata()
        if document_id in metadata:
            del metadata[document_id]
            self._save_metadata(metadata)
            return True
        
        return False
    
    def generate_document_id(self) -> str:
        """Generate a unique document ID"""
        return str(uuid.uuid4())

