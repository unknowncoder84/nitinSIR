/**
 * NSE Bhavcopy Analyzer - Frontend Logic
 * 4-Step Workflow: Upload → Select → Preview → Export
 */

const API_BASE = window.location.origin + '/api/analyzer';

// State
let sessionId = null;
let selectedOptionalColumns = [];
let availableColumns = { mandatory: [], optional: [] };

// DOM Elements
const fileInput = document.getElementById('file-input');
const fileInfo = document.getElementById('file-info');
const fileName = document.getElementById('file-name');
const uploadBtn = document.getElementById('upload-btn');
const validateSelectionBtn = document.getElementById('validate-selection-btn');
const fetchDataBtn = document.getElementById('fetch-data-btn');
const exportBtn = document.getElementById('export-btn');

// Step content divs
const step1Content = document.getElementById('step1-content');
const step2Content = document.getElementById('step2-content');
const step3Content = document.getElementById('step3-content');
const step4Content = document.getElementById('step4-content');

// Step indicators
const step1Indicator = document.getElementById('step1-indicator');
const step2Indicator = document.getElementById('step2-indicator');
const step3Indicator = document.getElementById('step3-indicator');
const step4Indicator = document.getElementById('step4-indicator');

// Step labels
const step1Label = document.getElementById('step1-label');
const step2Label = document.getElementById('step2-label');
const step3Label = document.getElementById('step3-label');
const step4Label = document.getElementById('step4-label');

// Progress lines
const line1 = document.getElementById('line1');
const line2 = document.getElementById('line2');
const line3 = document.getElementById('line3');

// Error/Success displays
const errorDisplay = document.getElementById('error-display');
const errorText = document.getElementById('error-text');
const successDisplay = document.getElementById('success-display');
const successText = document.getElementById('success-text');

// Event Listeners
fileInput.addEventListener('change', handleFileSelection);
uploadBtn.addEventListener('click', handleUpload);
validateSelectionBtn.addEventListener('click', handleValidateSelection);
fetchDataBtn.addEventListener('click', handleFetchData);
exportBtn.addEventListener('click', handleExport);

// Add export button for final step
const exportBtnFinal = document.getElementById('export-btn-final');
if (exportBtnFinal) {
    exportBtnFinal.addEventListener('click', handleExport);
}

/**
 * Handle file selection
 */
function handleFileSelection(event) {
    const file = event.target.files[0];
    if (file) {
        fileName.textContent = file.name;
        fileInfo.classList.remove('hidden');
        uploadBtn.disabled = false;
    }
}

/**
 * STEP 1: Upload bhavcopy file
 */
async function handleUpload() {
    const file = fileInput.files[0];
    if (!file) {
        showError('Please select a file');
        return;
    }

    uploadBtn.disabled = true;
    uploadBtn.textContent = 'Uploading...';
    hideMessages();

    try {
        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch(`${API_BASE}/upload`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            sessionId = data.session_id;
            availableColumns = data.columns;
            
            showSuccess(data.message);
            populateColumnSelection();
            goToStep(2);
        } else {
            showError(data.message);
            uploadBtn.disabled = false;
            uploadBtn.textContent = 'Upload & Validate';
        }
    } catch (error) {
        showError(`❌ Upload failed: ${error.message}`);
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Upload & Validate';
    }
}

/**
 * Populate column selection UI
 */
function populateColumnSelection() {
    const mandatoryDiv = document.getElementById('mandatory-columns');
    const optionalDiv = document.getElementById('optional-columns');

    // Update stats
    document.getElementById('total-rows-stat').textContent = availableColumns.mandatory.length + availableColumns.optional.length;
    document.getElementById('columns-stat').textContent = availableColumns.mandatory.length + availableColumns.optional.length;

    // Mandatory columns (locked)
    mandatoryDiv.innerHTML = '';
    availableColumns.mandatory.forEach(col => {
        const div = document.createElement('div');
        div.className = 'checkbox-item locked';
        div.innerHTML = `
            <input type="checkbox" checked disabled>
            <span class="text-sm font-medium text-green-300">${col}</span>
        `;
        mandatoryDiv.appendChild(div);
    });

    // Optional columns (selectable)
    optionalDiv.innerHTML = '';
    availableColumns.optional.forEach(col => {
        const div = document.createElement('div');
        div.className = 'checkbox-item';
        div.innerHTML = `
            <input type="checkbox" id="col-${col}" value="${col}" class="optional-column">
            <label for="col-${col}" class="cursor-pointer text-sm font-medium text-slate-200">${col}</label>
        `;
        optionalDiv.appendChild(div);
    });

    // Add change listeners
    document.querySelectorAll('.optional-column').forEach(checkbox => {
        checkbox.addEventListener('change', updateSelectedColumns);
    });
}

/**
 * Update selected columns array
 */
function updateSelectedColumns() {
    selectedOptionalColumns = Array.from(document.querySelectorAll('.optional-column:checked'))
        .map(cb => cb.value);
}

/**
 * STEP 2: Validate column selection
 */
async function handleValidateSelection() {
    updateSelectedColumns();

    if (selectedOptionalColumns.length === 0) {
        showError('❌ Please select at least one additional column.');
        return;
    }

    validateSelectionBtn.disabled = true;
    validateSelectionBtn.textContent = 'Validating...';
    hideMessages();

    try {
        const response = await fetch(`${API_BASE}/validate-selection`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: sessionId,
                selected_columns: selectedOptionalColumns
            })
        });

        const data = await response.json();

        if (data.success) {
            showSuccess(data.message);
            populateSortOptions();
            goToStep(3);
        } else {
            showError(data.message);
        }
    } catch (error) {
        showError(`❌ Validation failed: ${error.message}`);
    } finally {
        validateSelectionBtn.disabled = false;
        validateSelectionBtn.textContent = 'Validate Selection';
    }
}

/**
 * Populate sort dropdown with selected columns
 */
function populateSortOptions() {
    const sortColumn = document.getElementById('sort-column');
    sortColumn.innerHTML = '<option value="">-- No Sorting --</option>';
    
    const allColumns = [...availableColumns.mandatory, ...selectedOptionalColumns];
    allColumns.forEach(col => {
        const option = document.createElement('option');
        option.value = col;
        option.textContent = col;
        sortColumn.appendChild(option);
    });
}

/**
 * STEP 3: Fetch and preview data
 */
async function handleFetchData() {
    const sortBy = document.getElementById('sort-column').value;
    const sortOrder = document.getElementById('sort-order').value;

    fetchDataBtn.disabled = true;
    fetchDataBtn.textContent = 'Fetching...';
    hideMessages();

    try {
        const response = await fetch(`${API_BASE}/preview`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: sessionId,
                selected_columns: selectedOptionalColumns,
                sort_by: sortBy,
                sort_order: sortOrder
            })
        });

        const data = await response.json();

        if (data.success) {
            showSuccess(data.message);
            
            // Show visible columns badges
            const badgesDiv = document.getElementById('visible-columns-badges');
            badgesDiv.innerHTML = '';
            data.columns.forEach(col => {
                const badge = document.createElement('span');
                badge.className = 'column-badge';
                badge.textContent = col;
                badgesDiv.appendChild(badge);
            });
            
            // Display preview in Step 3
            displayPreview(data.preview, data.columns, data.total_rows);
            
            // Stay on Step 3 - don't move to Step 4 yet
            // User will click Export button to move to Step 4
        } else {
            showError(data.message);
        }
    } catch (error) {
        showError(`❌ Preview failed: ${error.message}`);
    } finally {
        fetchDataBtn.disabled = false;
        fetchDataBtn.textContent = 'Fetch Data';
    }
}

/**
 * Display preview table
 */
function displayPreview(data, columns, totalRows) {
    const previewContainer = document.getElementById('preview-container');
    const previewHeader = document.getElementById('preview-header');
    const previewBody = document.getElementById('preview-body');
    const totalRowsSpan = document.getElementById('total-rows');
    const showingCount = document.getElementById('showing-count');
    const totalPages = document.getElementById('total-pages');

    // Show container
    previewContainer.classList.remove('hidden');
    
    // Update counts
    const showing = Math.min(100, data.length);
    totalRowsSpan.textContent = totalRows;
    showingCount.textContent = showing;
    totalPages.textContent = Math.ceil(totalRows / 100);

    // Build header
    previewHeader.innerHTML = '<tr>' + 
        '<th style="width: 40px;">#</th>' +
        columns.map(col => `<th>${col.toUpperCase()}</th>`).join('') + 
        '</tr>';

    // Build body with row numbers
    previewBody.innerHTML = data.map((row, index) => {
        return '<tr>' + 
            `<td style="color: #64748b; font-weight: 600;">${index + 1}</td>` +
            columns.map(col => {
                let value = row[col];
                let displayValue = '';
                let style = '';
                
                // Format value based on type
                if (value === null || value === undefined || value === '') {
                    displayValue = '-';
                    style = 'color: #64748b;';
                } else if (typeof value === 'number') {
                    // Format numbers with commas
                    if (Number.isInteger(value)) {
                        displayValue = value.toLocaleString();
                    } else {
                        displayValue = value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                    }
                    style = 'color: #10b981; font-weight: 500;';
                } else if (col.toLowerCase().includes('date')) {
                    // Format dates
                    displayValue = value;
                    style = 'color: #3b82f6;';
                } else if (col.toLowerCase().includes('type') || col.toLowerCase().includes('option')) {
                    // Highlight option types
                    displayValue = value;
                    style = value === 'CE' ? 'color: #10b981; font-weight: 600;' : 'color: #ef4444; font-weight: 600;';
                } else {
                    displayValue = value;
                }
                
                return `<td style="${style}">${displayValue}</td>`;
            }).join('') + 
            '</tr>';
    }).join('');

    // Enable export button
    exportBtn.disabled = false;
}

/**
 * STEP 4: Export to Excel
 */
async function handleExport() {
    // Update Step 4 with export info
    const exportRowCount = document.getElementById('export-row-count');
    const exportColCount = document.getElementById('export-col-count');
    const totalRowsSpan = document.getElementById('total-rows');
    
    if (exportRowCount && totalRowsSpan) {
        exportRowCount.textContent = totalRowsSpan.textContent;
    }
    if (exportColCount) {
        exportColCount.textContent = selectedOptionalColumns.length + availableColumns.mandatory.length;
    }
    
    // Move to Step 4
    goToStep(4);
    
    // Disable both export buttons during export
    exportBtn.disabled = true;
    exportBtn.textContent = 'Exporting...';
    
    const exportBtnFinal = document.getElementById('export-btn-final');
    if (exportBtnFinal) {
        exportBtnFinal.disabled = true;
        exportBtnFinal.innerHTML = '<span class="loading inline-block mr-2"></span>Exporting...';
    }
    
    hideMessages();

    try {
        const response = await fetch(`${API_BASE}/export`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: sessionId
            })
        });

        if (response.ok) {
            // Download file
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            const date = new Date().toISOString().split('T')[0].replace(/-/g, '');
            a.download = `NSE_Bhavcopy_Filtered_${date}.xlsx`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);

            showSuccess('✅ Excel file downloaded successfully!');
            
            // Re-enable final export button
            if (exportBtnFinal) {
                exportBtnFinal.disabled = false;
                exportBtnFinal.innerHTML = `
                    <svg class="w-5 h-5 inline-block mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"></path>
                    </svg>
                    Download Again
                `;
            }
        } else {
            const data = await response.json();
            showError(data.message);
            
            // Re-enable buttons on error
            exportBtn.disabled = false;
            exportBtn.textContent = 'Export Excel';
            if (exportBtnFinal) {
                exportBtnFinal.disabled = false;
                exportBtnFinal.innerHTML = `
                    <svg class="w-5 h-5 inline-block mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"></path>
                    </svg>
                    Download Excel File
                `;
            }
        }
    } catch (error) {
        showError(`❌ Export failed: ${error.message}`);
        
        // Re-enable buttons on error
        exportBtn.disabled = false;
        exportBtn.textContent = 'Export Excel';
        if (exportBtnFinal) {
            exportBtnFinal.disabled = false;
            exportBtnFinal.innerHTML = `
                <svg class="w-5 h-5 inline-block mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"></path>
                </svg>
                Download Excel File
            `;
        }
    }
}

/**
 * Navigate to step with animations
 */
function goToStep(step) {
    // Hide all steps
    [step1Content, step2Content, step3Content, step4Content].forEach(el => {
        el.classList.add('hidden');
    });

    // Update indicators
    const indicators = [step1Indicator, step2Indicator, step3Indicator, step4Indicator];
    const labels = [step1Label, step2Label, step3Label, step4Label];
    const lines = [line1, line2, line3];
    
    indicators.forEach((indicator, index) => {
        const stepNum = index + 1;
        if (stepNum < step) {
            updateIndicator(indicator, 'complete');
            labels[index].classList.add('active');
        } else if (stepNum === step) {
            updateIndicator(indicator, 'active');
            labels[index].classList.add('active');
        } else {
            updateIndicator(indicator, 'inactive');
            labels[index].classList.remove('active');
        }
    });
    
    // Update progress lines
    lines.forEach((line, index) => {
        if (index < step - 1) {
            line.classList.add('complete');
        } else {
            line.classList.remove('complete');
        }
    });

    // Show current step
    switch(step) {
        case 1:
            step1Content.classList.remove('hidden');
            break;
        case 2:
            step2Content.classList.remove('hidden');
            break;
        case 3:
            step3Content.classList.remove('hidden');
            break;
        case 4:
            step4Content.classList.remove('hidden');
            break;
    }
}

/**
 * Update step indicator
 */
function updateIndicator(indicator, state) {
    indicator.className = 'step-circle';
    indicator.classList.add(state);
}

/**
 * Show error message
 */
function showError(message) {
    errorText.textContent = message;
    errorDisplay.classList.remove('hidden');
    successDisplay.classList.add('hidden');
}

/**
 * Show success message
 */
function showSuccess(message) {
    successText.textContent = message;
    successDisplay.classList.remove('hidden');
    errorDisplay.classList.add('hidden');
}

/**
 * Hide all messages
 */
function hideMessages() {
    errorDisplay.classList.add('hidden');
    successDisplay.classList.add('hidden');
}
