# BookWyrm Research Library

A local web application for managing a research library by uploading PDFs, extracting text using BookWyrm API, and querying documents with citations.

## Features

- **PDF Upload**: Upload PDF documents and extract text using BookWyrm API
- **Text Chunking**: Automatically chunk extracted text for efficient querying
- **Local Storage**: Store document chunks locally as pickle files
- **Document Querying**: Select one or more documents and ask questions
- **Citations**: Get answers with citations, reasoning, and source locations
- **Modern UI**: Clean, responsive web interface accessible via localhost

## Prerequisites

- Python 3.8 or higher
- BookWyrm API key (get one from [BookWyrm](https://bookwyrm.ai))

## Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd citation-engine
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your BookWyrm API key:
   ```
   BOOKWYRM_API_KEY=your-api-key-here
   ```

## Running the Application

1. **Start the FastAPI server:**

   Option 1 - Using the startup script:
   ```bash
   ./run.sh
   ```
   
   Option 2 - From the backend directory:
   ```bash
   cd backend
   python main.py
   ```
   
   Option 3 - Using uvicorn from project root:
   ```bash
   uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
   ```

2. **Access the application:**
   Open your browser and navigate to:
   ```
   http://localhost:8000
   ```

## Usage

### Uploading Documents

1. Click "Choose File" and select a PDF document
2. Click "Upload PDF"
3. Wait for the document to be processed (text extraction and chunking)
4. The document will appear in the Document Library section

### Querying Documents

1. Select one or more documents from the Document Library by checking the boxes
2. Enter your questions in the text area (one question per line)
3. Click "Query Selected Documents"
4. View the results, which include:
   - Answer text
   - Reasoning (if available, click to expand)
   - Citations with source document and character positions

## Project Structure

```
citation-engine/
├── backend/
│   ├── __init__.py
│   ├── main.py              # FastAPI application and routes
│   ├── models.py             # Pydantic models
│   ├── storage_service.py   # Pickle file storage management
│   └── bookwyrm_service.py  # BookWyrm API integration
├── frontend/
│   ├── index.html           # Main UI
│   ├── app.js               # Frontend logic
│   └── styles.css           # Styling
├── data/
│   ├── chunks/              # Pickle files with document chunks
│   └── metadata.json        # Document metadata
├── requirements.txt         # Python dependencies
├── .env.example            # Environment variable template
├── .gitignore              # Git ignore rules
└── README.md               # This file
```

## API Endpoints

### `POST /api/upload`
Upload a PDF file for processing.

**Request:** Multipart form data with `file` field

**Response:**
```json
{
  "document_id": "uuid",
  "filename": "document.pdf",
  "chunk_count": 42,
  "message": "Successfully uploaded and processed document.pdf"
}
```

### `GET /api/documents`
Get list of all uploaded documents.

**Response:**
```json
{
  "documents": [
    {
      "document_id": "uuid",
      "filename": "document.pdf",
      "upload_date": "2024-01-01T12:00:00",
      "chunk_count": 42
    }
  ]
}
```

### `POST /api/query`
Query selected documents with questions.

**Request:**
```json
{
  "document_ids": ["uuid1", "uuid2"],
  "questions": ["What is the main topic?", "Who are the authors?"]
}
```

**Response:**
```json
{
  "results": [
    {
      "question": "What is the main topic?",
      "answer": "The main topic is...",
      "reasoning": "Based on the analysis...",
      "citations": [
        {
          "text": "Relevant text excerpt",
          "start_char": 100,
          "end_char": 200,
          "document_id": "uuid",
          "document_name": "document.pdf"
        }
      ]
    }
  ]
}
```

## Configuration

### Chunk Size
The default chunk size is 1000 characters with 200 character overlap. You can modify this in `backend/bookwyrm_service.py`:

```python
chunks = bookwyrm_service.chunk_text(extracted_text, chunk_size=1000, overlap=200)
```

### Data Directory
The default data directory is `./data/`. You can change this in `backend/storage_service.py`:

```python
storage_service = StorageService(data_dir="./data")
```

## Troubleshooting

### API Key Issues
- Ensure your `.env` file exists and contains a valid `BOOKWYRM_API_KEY`
- Check that the API key is correct and has sufficient credits

### PDF Extraction Fails
- Verify the PDF is not corrupted or password-protected
- Ensure the PDF contains extractable text (not just images)

### Import Errors
- Make sure you're running from the project root directory
- Verify all dependencies are installed: `pip install -r requirements.txt`

### CORS Issues
- The application is configured to allow all origins for local development
- For production, update CORS settings in `backend/main.py`

## License

This project is provided as-is for research and educational purposes.

## Support

For issues related to:
- **BookWyrm API**: Visit [BookWyrm Documentation](https://bookwyrm-client.readthedocs.io/)
- **This Application**: Check the troubleshooting section above or review the code

