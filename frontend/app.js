// API base URL
const API_BASE = 'http://localhost:8000/api';

// State
let documents = [];
let selectedDocuments = new Set();

// DOM Elements
const pdfInput = document.getElementById('pdf-input');
const uploadBtn = document.getElementById('upload-btn');
const uploadStatus = document.getElementById('upload-status');
const refreshBtn = document.getElementById('refresh-btn');
const documentsList = document.getElementById('documents-list');
const questionsInput = document.getElementById('questions-input');
const queryBtn = document.getElementById('query-btn');
const queryStatus = document.getElementById('query-status');
const resultsSection = document.getElementById('results-section');
const resultsContainer = document.getElementById('results-container');
const clearResultsBtn = document.getElementById('clear-results-btn');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    loadDocuments();
    setupEventListeners();
});

// Event Listeners
function setupEventListeners() {
    uploadBtn.addEventListener('click', handleUpload);
    refreshBtn.addEventListener('click', loadDocuments);
    queryBtn.addEventListener('click', handleQuery);
    clearResultsBtn.addEventListener('click', clearResults);
}

// Upload PDF
async function handleUpload() {
    const file = pdfInput.files[0];
    if (!file) {
        showStatus(uploadStatus, 'Please select a PDF file', 'error');
        return;
    }

    if (!file.name.endsWith('.pdf')) {
        showStatus(uploadStatus, 'File must be a PDF', 'error');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Uploading...';
    showStatus(uploadStatus, 'Uploading and processing PDF...', 'info');

    try {
        const response = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Upload failed');
        }

        showStatus(uploadStatus, `Successfully uploaded ${data.filename} (${data.chunk_count} chunks)`, 'success');
        pdfInput.value = '';
        
        // Reload documents
        await loadDocuments();
    } catch (error) {
        showStatus(uploadStatus, `Error: ${error.message}`, 'error');
    } finally {
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Upload PDF';
    }
}

// Load Documents
async function loadDocuments() {
    try {
        const response = await fetch(`${API_BASE}/documents`);
        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Failed to load documents');
        }

        documents = data.documents;
        renderDocuments();
        updateQueryButton();
    } catch (error) {
        documentsList.innerHTML = `<p class="error">Error loading documents: ${error.message}</p>`;
    }
}

// Render Documents
function renderDocuments() {
    if (documents.length === 0) {
        documentsList.innerHTML = '<p class="empty-state">No documents uploaded yet.</p>';
        return;
    }

    const html = documents.map(doc => {
        const isSelected = selectedDocuments.has(doc.document_id);
        const uploadDate = new Date(doc.upload_date).toLocaleDateString();
        
        return `
            <div class="document-item">
                <label class="document-checkbox">
                    <input 
                        type="checkbox" 
                        value="${doc.document_id}"
                        ${isSelected ? 'checked' : ''}
                        onchange="toggleDocument('${doc.document_id}')"
                    />
                    <div class="document-info">
                        <div class="document-name">${escapeHtml(doc.filename)}</div>
                        <div class="document-meta">
                            Uploaded: ${uploadDate} | Chunks: ${doc.chunk_count}
                        </div>
                    </div>
                </label>
            </div>
        `;
    }).join('');

    documentsList.innerHTML = html;
}

// Toggle Document Selection
function toggleDocument(documentId) {
    if (selectedDocuments.has(documentId)) {
        selectedDocuments.delete(documentId);
    } else {
        selectedDocuments.add(documentId);
    }
    updateQueryButton();
}

// Update Query Button State
function updateQueryButton() {
    const hasSelection = selectedDocuments.size > 0;
    const hasQuestions = questionsInput.value.trim().length > 0;
    queryBtn.disabled = !(hasSelection && hasQuestions);
}

// Questions Input Listener
questionsInput.addEventListener('input', updateQueryButton);

// Handle Query
async function handleQuery() {
    const questionsText = questionsInput.value.trim();
    if (!questionsText) {
        showStatus(queryStatus, 'Please enter at least one question', 'error');
        return;
    }

    if (selectedDocuments.size === 0) {
        showStatus(queryStatus, 'Please select at least one document', 'error');
        return;
    }

    // Parse questions (one per line)
    const questions = questionsText
        .split('\n')
        .map(q => q.trim())
        .filter(q => q.length > 0);

    if (questions.length === 0) {
        showStatus(queryStatus, 'Please enter at least one valid question', 'error');
        return;
    }

    queryBtn.disabled = true;
    queryBtn.textContent = 'Querying...';
    showStatus(queryStatus, 'Querying documents...', 'info');
    resultsSection.style.display = 'none';

    try {
        const response = await fetch(`${API_BASE}/query`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                document_ids: Array.from(selectedDocuments),
                questions: questions
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Query failed');
        }

        renderResults(data.results);
        resultsSection.style.display = 'block';
        showStatus(queryStatus, `Retrieved ${data.results.length} answer(s)`, 'success');
    } catch (error) {
        showStatus(queryStatus, `Error: ${error.message}`, 'error');
    } finally {
        queryBtn.disabled = false;
        queryBtn.textContent = 'Query Selected Documents';
    }
}

// Render Results
function renderResults(results) {
    if (results.length === 0) {
        resultsContainer.innerHTML = '<p class="empty-state">No results to display.</p>';
        return;
    }

    const html = results.map((result, index) => {
        const hasReasoning = result.reasoning && result.reasoning.trim().length > 0;
        const hasCitations = result.citations && result.citations.length > 0;
        
        return `
            <div class="result-item">
                <div class="result-question">
                    <strong>Q${index + 1}:</strong> ${escapeHtml(result.question)}
                </div>
                <div class="result-answer">
                    <strong>Answer:</strong>
                    <div class="answer-text">${escapeHtml(result.answer || 'No answer provided.')}</div>
                </div>
                ${hasReasoning ? `
                    <details class="result-reasoning">
                        <summary>Reasoning</summary>
                        <div class="reasoning-text">${escapeHtml(result.reasoning)}</div>
                    </details>
                ` : ''}
                ${hasCitations ? `
                    <div class="result-citations">
                        <strong>Citations (${result.citations.length}):</strong>
                        <ul class="citations-list">
                            ${result.citations.map(citation => `
                                <li class="citation-item">
                                    <div class="citation-text">${escapeHtml(citation.text)}</div>
                                    <div class="citation-source">
                                        Source: ${escapeHtml(citation.document_name)} 
                                        (Position: ${citation.start_char}-${citation.end_char})
                                    </div>
                                </li>
                            `).join('')}
                        </ul>
                    </div>
                ` : ''}
            </div>
        `;
    }).join('');

    resultsContainer.innerHTML = html;
}

// Clear Results
function clearResults() {
    resultsContainer.innerHTML = '';
    resultsSection.style.display = 'none';
    queryStatus.textContent = '';
}

// Show Status Message
function showStatus(element, message, type) {
    element.textContent = message;
    element.className = `status-message ${type}`;
    
    if (type === 'success') {
        setTimeout(() => {
            element.textContent = '';
            element.className = 'status-message';
        }, 5000);
    }
}

// Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

