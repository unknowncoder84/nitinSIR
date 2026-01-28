/**
 * NSE F&O Bhavcopy Processor - Frontend JavaScript
 * 
 * Handles UI interactions for file upload, processing, and download.
 * Requirements: 5.3, 5.4, 5.5
 */

// API Configuration
const API_BASE_URL = window.location.origin;
const API_ENDPOINTS = {
    upload: `${API_BASE_URL}/api/upload`,
    process: `${API_BASE_URL}/api/process`,
    status: `${API_BASE_URL}/api/status`
};

// Application State
let currentSessionId = null;
let statusPollInterval = null;

// DOM Elements
const fileInput = document.getElementById('fileInput');
const fileNameDisplay = document.getElementById('fileNameDisplay');
const uploadButton = document.getElementById('uploadButton');
const uploadStatus = document.getElementById('uploadStatus');
const processButton = document.getElementById('processButton');
const progressIndicator = document.getElementById('progressIndicator');
const downloadButton = document.getElementById('downloadButton');
const downloadInfo = document.getElementById('downloadInfo');
const errorDisplay = document.getElementById('errorDisplay');
const errorText = document.getElementById('errorText');
const closeError = document.getElementById('closeError');

/**
 * Initialize event listeners when DOM is loaded
 */
document.addEventListener('DOMContentLoaded', () => {
    // File input change handler
    fileInput.addEventListener('change', handleFileSelection);
    
    // Upload button click handler
    uploadButton.addEventListener('click', handleFileUpload);
    
    // Process button click handler
    processButton.addEventListener('click', handleProcessRequest);
    
    // Download button click handler
    downloadButton.addEventListener('click', handleDownload);
    
    // Close error button handler
    closeError.addEventListener('click', hideError);
});

/**
 * Handle file selection from input
 * Requirements: 5.1 - File upload component
 */
function handleFileSelection(event) {
    const files = event.target.files;
    
    if (files && files.length > 0) {
        // Display selected filename(s)
        if (files.length === 1) {
            fileNameDisplay.textContent = files[0].name;
        } else {
            fileNameDisplay.textContent = `${files.length} files selected`;
        }
        
        // Add visual feedback to label
        const label = document.querySelector('.file-input-label');
        label.classList.add('has-file');
        
        // Enable upload button
        uploadButton.disabled = false;
        
        // Clear previous status messages
        uploadStatus.textContent = '';
        uploadStatus.className = 'status-message';
        hideError();
    } else {
        // Reset if no file selected
        fileNameDisplay.textContent = 'Choose file(s)...';
        const label = document.querySelector('.file-input-label');
        label.classList.remove('has-file');
        uploadButton.disabled = true;
    }
}

/**
 * Handle file upload via FormData and POST to /api/upload
 * Requirements: 5.3 - Display progress indicator
 */
async function handleFileUpload() {
    const files = fileInput.files;
    
    if (!files || files.length === 0) {
        showError('Please select one or more files to upload');
        return;
    }
    
    // Validate file extensions
    const validExtensions = ['.txt', '.csv'];
    const allSymbols = [];
    
    for (let file of files) {
        const fileExtension = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
        
        if (!validExtensions.includes(fileExtension)) {
            showError(`Invalid file format: ${file.name}. Please upload only .txt or .csv files`);
            return;
        }
    }
    
    // Set uploading state
    document.body.className = 'state-uploading';
    
    // Disable upload button during upload
    uploadButton.disabled = true;
    uploadButton.innerHTML = '<span class="spinner"></span> Uploading...';
    
    // Clear previous messages
    uploadStatus.textContent = '';
    hideError();
    
    try {
        // Process each file and collect all symbols
        let totalSymbols = 0;
        let symbolPreview = [];
        let sessionId = currentSessionId; // Use existing session if available
        
        for (let i = 0; i < files.length; i++) {
            const file = files[i];
            
            // Create FormData and append file
            const formData = new FormData();
            formData.append('file', file);
            
            // Prepare headers
            const headers = {};
            if (sessionId) {
                headers['X-Session-Id'] = sessionId;
            }
            
            // POST to /api/upload
            const response = await fetch(API_ENDPOINTS.upload, {
                method: 'POST',
                headers: headers,
                body: formData
            });
            
            const data = await response.json();
            
            if (response.ok) {
                // Success - store session ID (use for subsequent uploads)
                sessionId = data.session_id;
                currentSessionId = sessionId;
                totalSymbols = data.symbol_count; // This is the cumulative count
                
                // Collect symbol preview
                if (data.symbols && symbolPreview.length < 10) {
                    symbolPreview = data.symbols.slice(0, 10);
                }
            } else {
                // Error response from server
                throw new Error(`${file.name}: ${data.message || 'Upload failed'}`);
            }
        }
        
        // Display success message
        uploadStatus.textContent = `✓ Successfully uploaded ${totalSymbols} symbols from ${files.length} file(s)`;
        uploadStatus.className = 'status-message success';
        
        // Show symbol preview if available
        if (symbolPreview.length > 0) {
            const preview = symbolPreview.join(', ');
            uploadStatus.textContent += ` (Preview: ${preview}${totalSymbols > 10 ? '...' : ''})`;
        }
        
        // Enable process button
        processButton.disabled = false;
        
        // Reset upload button
        uploadButton.innerHTML = 'Upload Symbols';
        uploadButton.disabled = false;
        
        // Set idle state
        document.body.className = 'state-idle';
        
    } catch (error) {
        console.error('Upload error:', error);
        showError(error.message || 'Failed to upload files. Please try again.');
        
        // Re-enable upload button
        uploadButton.disabled = false;
        uploadButton.innerHTML = 'Upload Symbols';
        
        // Set error state
        document.body.className = 'state-error';
    }
}

/**
 * Handle process button click to POST to /api/process
 * Requirements: 5.3 - Display progress indicator during processing
 */
async function handleProcessRequest() {
    if (!currentSessionId) {
        showError('Please upload a symbol file first');
        return;
    }
    
    // Set processing state
    document.body.className = 'state-processing';
    
    // Disable process button
    processButton.disabled = true;
    processButton.innerHTML = '<span class="spinner"></span> Processing...';
    
    // Show progress indicator
    showProgress();
    
    // Hide download button and info
    downloadButton.style.display = 'none';
    downloadInfo.textContent = '';
    hideError();
    
    try {
        // Get selected output type
        const outputType = document.querySelector('input[name="outputType"]:checked').value;
        
        // POST to /api/process with session_id and output_type
        const response = await fetch(API_ENDPOINTS.process, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: currentSessionId,
                output_type: outputType
            })
        });
        
        if (response.ok) {
            // Success - file is ready for download
            // Get the blob from response
            const blob = await response.blob();
            
            // Extract filename from Content-Disposition header
            const contentDisposition = response.headers.get('Content-Disposition');
            let filename = 'bhavcopy_filtered.xlsx';
            let isZip = false;
            
            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
                if (filenameMatch && filenameMatch[1]) {
                    filename = filenameMatch[1].replace(/['"]/g, '');
                    isZip = filename.endsWith('.zip');
                }
            }
            
            // Create download URL
            const downloadUrl = window.URL.createObjectURL(blob);
            
            // Store download info for download button
            downloadButton.dataset.url = downloadUrl;
            downloadButton.dataset.filename = filename;
            downloadButton.dataset.isZip = isZip;
            
            // Hide progress indicator
            hideProgress();
            
            // Show download button
            downloadButton.style.display = 'inline-flex';
            
            // Update button text based on file type
            if (isZip) {
                downloadButton.innerHTML = '📦 Download ZIP File';
            } else {
                downloadButton.innerHTML = '📄 Download Excel File';
            }
            
            // Poll status to get summary information
            await pollStatus();
            
            // Re-enable process button
            processButton.disabled = false;
            processButton.innerHTML = 'Fetch & Process Bhavcopy';
            
            // Set complete state
            document.body.className = 'state-complete';
            
        } else {
            // Error response
            const data = await response.json();
            throw new Error(data.message || 'Processing failed');
        }
        
    } catch (error) {
        console.error('Processing error:', error);
        hideProgress();
        showError(error.message || 'Failed to process Bhavcopy. Please try again.');
        
        // Re-enable process button
        processButton.disabled = false;
        processButton.innerHTML = 'Fetch & Process Bhavcopy';
        
        // Set error state
        document.body.className = 'state-error';
    }
}

/**
 * Poll /api/status endpoint for processing status and summary
 * Requirements: 5.3 - Progress indication, 6.3 - Display Bhavcopy date
 */
async function pollStatus() {
    if (!currentSessionId) {
        return;
    }
    
    try {
        const response = await fetch(`${API_ENDPOINTS.status}/${currentSessionId}`);
        
        if (response.ok) {
            const data = await response.json();
            
            if (data.status === 'complete') {
                // Display summary information
                let infoText = '✓ Processing complete! ';
                
                if (data.bhavcopy_date) {
                    infoText += `Bhavcopy date: ${data.bhavcopy_date}. `;
                }
                
                if (data.calls_count !== undefined && data.puts_count !== undefined) {
                    infoText += `Found ${data.calls_count} Call options and ${data.puts_count} Put options.`;
                }
                
                downloadInfo.textContent = infoText;
                downloadInfo.className = 'info-message success';
                
            } else if (data.status === 'error') {
                // Display error message
                showError(data.message || 'An error occurred during processing');
            }
        }
        
    } catch (error) {
        console.error('Status poll error:', error);
        // Don't show error to user for status polling failures
    }
}

/**
 * Trigger file download on completion
 * Requirements: 5.4 - Display download button on completion
 */
function handleDownload() {
    const downloadUrl = downloadButton.dataset.url;
    const filename = downloadButton.dataset.filename;
    const isZip = downloadButton.dataset.isZip === 'true';
    
    if (!downloadUrl) {
        showError('No file available for download');
        return;
    }
    
    // Create temporary anchor element and trigger download
    const a = document.createElement('a');
    a.href = downloadUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    
    // Update download info
    if (isZip) {
        downloadInfo.textContent = '✓ ZIP file downloaded! Extract to access individual Excel files.';
    } else {
        downloadInfo.textContent = '✓ Excel file downloaded! Check your downloads folder.';
    }
    downloadInfo.className = 'info-message success';
}

/**
 * Show progress indicator
 * Requirements: 5.3 - Display progress indicator during processing
 */
function showProgress() {
    progressIndicator.style.display = 'block';
    
    // Animate progress bar
    const progressBarFill = progressIndicator.querySelector('.progress-bar-fill');
    progressBarFill.style.animation = 'progress 2s ease-in-out infinite';
}

/**
 * Hide progress indicator
 */
function hideProgress() {
    progressIndicator.style.display = 'none';
}

/**
 * Display error messages from backend
 * Requirements: 5.5 - Display error messages
 */
function showError(message) {
    errorText.textContent = message;
    errorDisplay.classList.add('show');
    document.body.className = 'state-error';
}

/**
 * Hide error message display
 */
function hideError() {
    errorDisplay.classList.remove('show');
    errorText.textContent = '';
    // Only reset to idle if we're in error state
    if (document.body.className === 'state-error') {
        document.body.className = 'state-idle';
    }
}

/**
 * Clear all state and reset UI
 */
function resetUI() {
    currentSessionId = null;
    fileInput.value = '';
    fileNameDisplay.textContent = 'Choose file(s)...';
    const label = document.querySelector('.file-input-label');
    label.classList.remove('has-file');
    uploadButton.disabled = true;
    processButton.disabled = true;
    downloadButton.style.display = 'none';
    uploadStatus.textContent = '';
    downloadInfo.textContent = '';
    hideProgress();
    hideError();
    document.body.className = 'state-idle';
}
