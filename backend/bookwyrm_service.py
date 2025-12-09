import os
from typing import List, Dict, Optional
from bookwyrm import AsyncBookWyrmClient
from bookwyrm.models import (
    TextSpan, 
    TextSpanResult,
    PDFStreamPageResponse,
    PDFStreamComplete,
    PDFStreamError,
    PDFStreamMetadata,
    CitationStreamResponse,
    CitationSummaryResponse,
    CitationProgressUpdate,
    CitationErrorResponse,
    Citation,
    ResponseFormat,
    TextResult,
    PhraseProgressUpdate,
    SummaryResponse,
    SummarizeProgressUpdate,
    SummarizeErrorResponse
)


class BookWyrmService:
    """Service for interacting with BookWyrm API"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("BOOKWYRM_API_KEY")
        if not self.api_key:
            raise ValueError("BOOKWYRM_API_KEY must be provided via environment variable or constructor")
    
    async def extract_pdf_text(self, pdf_bytes: bytes) -> str:
        """
        Extract text from PDF using BookWyrm API
        
        Args:
            pdf_bytes: PDF file content as bytes
            
        Returns:
            Extracted text as string
        """
        async with AsyncBookWyrmClient(api_key=self.api_key) as client:
            extracted_text = ""
            async for response in client.stream_extract_pdf(pdf_bytes=pdf_bytes):
                # Handle PDFStreamPageResponse - contains page_data with text
                if isinstance(response, PDFStreamPageResponse):
                    if hasattr(response, 'page_data') and response.page_data:
                        page_data = response.page_data
                        # page_data is a PDFPage object with text_blocks
                        if hasattr(page_data, 'text_blocks') and page_data.text_blocks:
                            # text_blocks is a list of PDFTextElement objects
                            for text_block in page_data.text_blocks:
                                # PDFTextElement has a 'text' attribute
                                if hasattr(text_block, 'text') and text_block.text:
                                    extracted_text += text_block.text + " "
                                elif isinstance(text_block, str):
                                    extracted_text += text_block + " "
                        # Fallback: check if page_data has text directly
                        elif isinstance(page_data, str):
                            extracted_text += page_data
                        elif hasattr(page_data, 'text'):
                            extracted_text += page_data.text
                
                # Handle PDFStreamError
                elif isinstance(response, PDFStreamError):
                    error_msg = getattr(response, 'message', 'Unknown error')
                    raise ValueError(f"BookWyrm PDF extraction error: {error_msg}")
                
                # Handle PDFStreamComplete - just metadata, no text
                elif isinstance(response, PDFStreamComplete):
                    # This is just a completion message, no text to extract
                    pass
                
                # Handle PDFStreamMetadata - just metadata, no text
                elif isinstance(response, PDFStreamMetadata):
                    # This is just metadata, no text to extract
                    pass
                
                # Fallback: handle string responses
                elif isinstance(response, str):
                    extracted_text += response
                
                # Fallback: handle TextSpanResult directly
                elif isinstance(response, TextSpanResult):
                    if hasattr(response, 'text') and response.text:
                        extracted_text += response.text
                
                # Fallback: check for text attribute
                elif hasattr(response, 'text'):
                    extracted_text += response.text
            
            return extracted_text
    
    async def process_text_to_phrases(self, text: str) -> List[TextSpanResult]:
        """
        Process text into phrases using BookWyrm Text Processing API
        
        Args:
            text: Raw text to process
            
        Returns:
            List of TextSpanResult objects with text and character positions
        """
        async with AsyncBookWyrmClient(api_key=self.api_key) as client:
            phrases = []
            async for response in client.stream_process_text(
                text=text, 
                response_format=ResponseFormat.WITH_OFFSETS
            ):
                # Handle TextSpanResult - phrase with position information
                if isinstance(response, TextSpanResult):
                    phrases.append(response)
                
                # Handle TextResult - phrase without position (shouldn't happen with WITH_OFFSETS)
                elif isinstance(response, TextResult):
                    # Convert to TextSpanResult with approximate positions
                    # This is a fallback in case WITH_OFFSETS doesn't work as expected
                    phrases.append(TextSpanResult(
                        text=response.text,
                        start_char=0,  # Approximate
                        end_char=len(response.text)
                    ))
                
                # Handle PhraseProgressUpdate - just progress information
                elif isinstance(response, PhraseProgressUpdate):
                    # Progress updates, can be logged if needed
                    pass
            
            return phrases
    
    async def summarize_phrases(self, phrases: List[TextSpan]) -> str:
        """
        Summarize phrases using BookWyrm General Summarization API
        
        Args:
            phrases: List of TextSpan objects (phrases) to summarize
            
        Returns:
            Summary text as string
        """
        async with AsyncBookWyrmClient(api_key=self.api_key) as client:
            summary_text = None
            
            async for response in client.stream_summarize(phrases=phrases):
                # Handle SummaryResponse - contains the final summary
                if isinstance(response, SummaryResponse):
                    if hasattr(response, 'summary') and response.summary:
                        summary_text = response.summary
                
                # Handle SummarizeProgressUpdate - progress updates
                elif isinstance(response, SummarizeProgressUpdate):
                    # Progress updates, can be logged if needed
                    pass
                
                # Handle SummarizeErrorResponse - errors
                elif isinstance(response, SummarizeErrorResponse):
                    error_msg = getattr(response, 'error', 'Unknown error')
                    raise ValueError(f"BookWyrm summarization error: {error_msg}")
            
            if not summary_text:
                raise ValueError("No summary was generated from the phrases")
            
            return summary_text
    
    def chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """
        Split text into overlapping chunks
        
        Args:
            text: Text to chunk
            chunk_size: Maximum size of each chunk in characters
            overlap: Number of characters to overlap between chunks
            
        Returns:
            List of text chunks
        """
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            
            # Try to break at sentence boundary if possible
            if end < len(text):
                # Look for sentence endings near the end
                last_period = chunk.rfind('.')
                last_newline = chunk.rfind('\n')
                break_point = max(last_period, last_newline)
                
                if break_point > chunk_size * 0.7:  # Only use if not too early
                    chunk = chunk[:break_point + 1]
                    end = start + break_point + 1
            
            chunks.append(chunk.strip())
            
            # Move start position with overlap
            start = end - overlap
            if start >= len(text):
                break
        
        return chunks
    
    async def get_citations(
        self, 
        phrases: List[TextSpan], 
        question: str,
        document_id: str,
        document_name: str
    ) -> Dict:
        """
        Get citations for a question from phrases using BookWyrm API
        
        Args:
            phrases: List of TextSpan objects (phrases) to search
            question: Question to answer
            document_id: ID of the document
            document_name: Name of the document
            
        Returns:
            Dictionary with answer, reasoning, and citations
        """
        # Phrases are already TextSpan objects, so we can use them directly
        async with AsyncBookWyrmClient(api_key=self.api_key) as client:
            all_citations = []  # Collect all Citation objects
            
            # Build a map of phrase indices to character positions for citation mapping
            phrase_char_map = {}
            for i, phrase in enumerate(phrases):
                phrase_char_map[i] = phrase.start_char if hasattr(phrase, 'start_char') else 0
            
            async for response in client.stream_citations(chunks=phrases, question=question):
                # Console log the response for debugging
                print(f"Citation response: {response}")
                print(f"Response type: {type(response)}")
                if hasattr(response, '__dict__'):
                    print(f"Response attributes: {response.__dict__}")
                
                # Handle CitationStreamResponse - contains individual citations
                if isinstance(response, CitationStreamResponse):
                    if hasattr(response, 'citation') and response.citation:
                        all_citations.append(response.citation)
                
                # Handle CitationSummaryResponse - final summary
                elif isinstance(response, CitationSummaryResponse):
                    # This is just metadata about the total citations
                    pass
                
                # Handle CitationProgressUpdate - progress updates
                elif isinstance(response, CitationProgressUpdate):
                    # This is just progress information
                    pass
                
                # Handle CitationErrorResponse - errors
                elif isinstance(response, CitationErrorResponse):
                    error_msg = getattr(response, 'message', 'Unknown error')
                    raise ValueError(f"BookWyrm citation error: {error_msg}")
            
            if not all_citations:
                return {
                    'answer': "No relevant citations found for this question.",
                    'reasoning': None,
                    'citations': []
                }
            
            # Filter citations by quality for the answer
            # Quality scores: 0=unrelated, 1=weakly related, 2=somewhat relevant, 3=highly relevant, 4=perfectly answers
            # Only use citations with quality >= 3 (highly relevant or perfectly answers) for the answer
            high_quality_citations = [
                c for c in all_citations 
                if hasattr(c, 'quality') and c.quality >= 3
            ]
            
            # If no highly relevant citations, use top 3 by quality
            if not high_quality_citations:
                high_quality_citations = sorted(
                    all_citations, 
                    key=lambda c: getattr(c, 'quality', 0), 
                    reverse=True
                )[:3]
            
            # Sort citations by quality (highest first) and limit to top 10 for answer
            sorted_citations = sorted(
                high_quality_citations,
                key=lambda c: getattr(c, 'quality', 0),
                reverse=True
            )[:10]
            
            # Combine all relevant citations into a single answer
            answer_parts = []
            reasoning_parts = []
            
            for citation in sorted_citations:
                if hasattr(citation, 'text') and citation.text:
                    answer_parts.append(citation.text.strip())
                    if hasattr(citation, 'reasoning') and citation.reasoning:
                        reasoning_parts.append(citation.reasoning.strip())
            
            # Combine all answers with double newline separator
            if answer_parts:
                answer_text = "\n\n".join(answer_parts)
                # Combine reasoning if available
                reasoning = "\n\n".join(reasoning_parts) if reasoning_parts else None
            else:
                answer_text = "No answer could be extracted from the citations."
                reasoning = None
            
            # Build citation info list from high-quality citations (limit to top 10 for display)
            citations = []
            sorted_citations_for_display = sorted(
                high_quality_citations,
                key=lambda c: getattr(c, 'quality', 0),
                reverse=True
            )[:10]
            
            for citation in sorted_citations_for_display:
                if hasattr(citation, 'text') and citation.text:
                    # Calculate character positions from phrase indices
                    start_char = 0
                    end_char = len(citation.text)
                    if hasattr(citation, 'start_chunk') and citation.start_chunk is not None:
                        phrase_idx = citation.start_chunk
                        if phrase_idx < len(phrases):
                            phrase = phrases[phrase_idx]
                            start_char = phrase.start_char if hasattr(phrase, 'start_char') else phrase_char_map.get(phrase_idx, 0)
                    if hasattr(citation, 'end_chunk') and citation.end_chunk is not None:
                        phrase_idx = citation.end_chunk
                        if phrase_idx < len(phrases):
                            phrase = phrases[phrase_idx]
                            end_char = phrase.end_char if hasattr(phrase, 'end_char') else phrase.start_char + len(phrase.text) if hasattr(phrase, 'start_char') else len(citation.text)
                    
                    citations.append({
                        'text': citation.text,
                        'start_char': start_char,
                        'end_char': end_char,
                        'document_id': document_id,
                        'document_name': document_name
                    })
            
            return {
                'answer': answer_text.strip(),
                'reasoning': reasoning,
                'citations': citations
            }

