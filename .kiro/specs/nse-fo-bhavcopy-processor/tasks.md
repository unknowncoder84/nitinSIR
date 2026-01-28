# Implementation Plan: NSE F&O Bhavcopy Processor

## Overview

This implementation plan breaks down the NSE F&O Bhavcopy Processor into discrete coding tasks. The approach follows an incremental development strategy: core components first, then integration, followed by testing and UI polish. Each task builds on previous work to ensure continuous validation.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create directory structure: `app/`, `tests/unit/`, `tests/property/`, `static/`, `templates/`
  - Create `requirements.txt` with dependencies: Flask, pandas, requests, openpyxl, hypothesis, pytest
  - Create basic Flask application skeleton with CORS configuration
  - Set up logging configuration
  - _Requirements: 7.4_

- [ ] 2. Implement File Handler component
  - [x] 2.1 Create FileHandler class with validation and parsing methods
    - Implement `validate_file()` to check file extensions (.txt, .csv)
    - Implement `parse_symbols()` to extract, normalize (uppercase), and trim symbols
    - Handle both .txt (one per line) and .csv (first column) formats
    - Remove duplicates from symbol list
    - _Requirements: 1.1, 1.2, 1.3, 8.1, 8.2_
  
  - [ ]* 2.2 Write property test for symbol normalization
    - **Property 3: Symbol Normalization**
    - **Validates: Requirements 8.1, 8.2**
  
  - [ ]* 2.3 Write unit tests for file validation
    - Test valid .txt and .csv files
    - Test invalid file formats
    - Test empty files
    - _Requirements: 1.4, 1.5_

- [ ] 3. Implement Bhavcopy Fetcher component
  - [x] 3.1 Create BhavcopyFetcher class with URL construction and fetching methods
    - Implement `construct_url()` to format date as DDMMMYYYY
    - Implement `get_request_headers()` with Chrome User-Agent, Referer, Accept headers
    - Implement `fetch_bhavcopy()` with retry logic (3 attempts, exponential backoff: 1s, 2s, 4s)
    - Implement `fetch_latest_available()` with 7-day fallback logic
    - Log all HTTP requests and responses
    - _Requirements: 2.1, 2.2, 2.3, 2.5, 6.1, 6.2, 7.1, 7.2, 7.3, 7.4_
  
  - [ ]* 3.2 Write property test for URL construction
    - **Property 4: URL Construction Correctness**
    - **Validates: Requirements 2.1**
  
  - [ ]* 3.3 Write property test for request headers
    - **Property 5: Request Headers Presence**
    - **Validates: Requirements 2.2, 7.2**
  
  - [ ]* 3.4 Write property test for retry logic
    - **Property 6: Retry Logic with Exponential Backoff**
    - **Validates: Requirements 2.5, 7.3**
  
  - [ ]* 3.5 Write property test for trading holiday fallback
    - **Property 7: Trading Holiday Fallback**
    - **Validates: Requirements 2.3, 6.1, 6.2**
  
  - [ ]* 3.6 Write unit tests for fetch error handling
    - Test HTTP 404, 403, 500 responses
    - Test network timeout
    - Test exhausted retries
    - _Requirements: 2.6, 6.4_

- [x] 4. Checkpoint - Ensure fetcher tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 5. Implement Data Processor component
  - [x] 5.1 Create DataProcessor class with unzip, parse, and filter methods
    - Implement `unzip_in_memory()` using zipfile module (no disk I/O)
    - Implement `parse_csv()` using pandas with encoding handling
    - Implement `filter_by_symbols()` with case-insensitive matching
    - Implement `separate_by_option_type()` to split CE and PE rows
    - _Requirements: 3.1, 3.2, 3.3, 3.5, 3.6, 8.3_
  
  - [ ]* 5.2 Write property test for in-memory processing
    - **Property 8: In-Memory Processing**
    - **Validates: Requirements 2.4, 3.1**
  
  - [ ]* 5.3 Write property test for column preservation
    - **Property 9: Column Preservation**
    - **Validates: Requirements 3.4, 4.6**
  
  - [ ]* 5.4 Write property test for symbol filtering
    - **Property 10: Symbol Filtering Correctness**
    - **Validates: Requirements 3.3, 8.3**
  
  - [ ]* 5.5 Write property test for option type separation
    - **Property 11: Option Type Separation**
    - **Validates: Requirements 4.4, 4.5**
  
  - [ ]* 5.6 Write unit tests for data processing edge cases
    - Test corrupted zip files
    - Test missing CSV columns
    - Test encoding issues
    - Test no matching symbols
    - _Requirements: 8.4_

- [ ] 6. Implement Excel Generator component
  - [x] 6.1 Create ExcelGenerator class with workbook creation methods
    - Implement `create_workbook()` using openpyxl
    - Create two worksheets: "Calls" and "Puts"
    - Populate sheets with filtered data and headers
    - Implement `add_summary_info()` to include counts
    - Return BytesIO object for in-memory file
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 8.5_
  
  - [x] 6.1.1 Add date formatting to Excel Generator
    - Implement `format_date_columns()` method
    - Detect date columns (EXPIRY_DT, TIMESTAMP, etc.)
    - Convert dates using: `pd.to_datetime(df['column']).dt.strftime('%d-%b-%Y')`
    - Ensure no timestamps (00:00:00) appear in Excel cells
    - Log date formatting operations
    - _Requirements: 4.8, 4.9, 4.10, 9.1, 9.2, 9.3, 9.4, 9.5_
  
  - [ ]* 6.2 Write property test for Excel workbook structure
    - **Property 12: Excel Workbook Structure**
    - **Validates: Requirements 4.1, 4.2, 4.3**
  
  - [ ]* 6.3 Write property test for summary information
    - **Property 16: Summary Information**
    - **Validates: Requirements 8.5**
  
  - [ ]* 6.3.1 Write property test for date formatting
    - **Property 17: Date Formatting in Excel**
    - **Validates: Requirements 4.8, 4.9, 9.1, 9.2, 9.3, 9.4**
  
  - [ ]* 6.4 Write unit tests for Excel generation
    - Test empty data (no matching symbols)
    - Test large datasets (1000+ rows)
    - Test special characters in data
    - Test date formatting with various date formats
    - _Requirements: 4.7_

- [ ] 7. Checkpoint - Ensure core components work together
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 8. Implement Backend API endpoints
  - [x] 8.1 Create Flask routes for upload, process, and status
    - Implement `POST /api/upload` endpoint with file validation
    - Implement `POST /api/process` endpoint with session handling
    - Implement `GET /api/status/{session_id}` endpoint
    - Create ProcessingSession data model for session management
    - Store sessions in-memory (or Redis for production)
    - Set appropriate CORS headers
    - _Requirements: 5.2, 5.3, 5.4, 5.5_
  
  - [x] 8.2 Wire components together in process endpoint
    - Call FileHandler to parse uploaded symbols
    - Call BhavcopyFetcher to retrieve latest file
    - Call DataProcessor to filter data
    - Call ExcelGenerator to create output file
    - Handle errors at each stage and update session status
    - Return Excel file with appropriate headers
    - _Requirements: 2.4, 6.3_
  
  - [ ]* 8.3 Write integration tests for API endpoints
    - Test complete upload → process → download flow
    - Test error handling at each stage
    - Test concurrent requests
    - _Requirements: 5.2, 5.3, 5.4, 5.5_

- [ ] 9. Implement Frontend UI
  - [x] 9.1 Create HTML template with file upload and download interface
    - Create file input with accept=".txt,.csv"
    - Create upload button
    - Create process button
    - Create download button (hidden initially)
    - Create progress indicator (hidden initially)
    - Create error message display area
    - _Requirements: 5.1, 5.2_
  
  - [x] 9.2 Implement JavaScript for UI interactions
    - Handle file upload via FormData and POST to /api/upload
    - Handle process button click to POST to /api/process
    - Implement progress bar display during processing
    - Poll /api/status endpoint for long-running operations
    - Trigger file download on completion
    - Display error messages from backend
    - _Requirements: 5.3, 5.4, 5.5_
  
  - [x] 9.3 Add CSS styling for clean, modern design
    - Create responsive layout for desktop and tablet
    - Style buttons, progress bar, and error messages
    - Add visual feedback for different states (idle, uploading, processing, complete, error)
    - _Requirements: 5.6_
  
  - [ ] 9.3.1 Enhance UI with dark theme and processing console
    - Implement dark-themed professional dashboard design
    - Add Processing Console component with real-time log display
    - Display operation logs: "Fetching from NSE...", "Cleaning Timestamps...", "Generating Excel..."
    - Update CSS for dark theme with modern card-based layout
    - Add smooth animations and transitions
    - _Requirements: 5.7, 5.8, 5.9, 5.10, 5.11_
  
  - [x] 9.3.2 Update backend to emit processing logs
    - Modify process endpoint to emit status updates
    - Add log messages for each processing stage
    - Update status endpoint to return current operation message
    - Implement WebSocket or SSE for real-time log streaming (optional)
    - _Requirements: 5.8, 5.9, 5.10, 5.11_
  
  - [ ]* 9.4 Write property tests for UI state transitions
    - **Property 13: Progress Indication**
    - **Validates: Requirements 5.3**
    - **Property 14: Error Message Display**
    - **Validates: Requirements 5.5**
    - **Property 15: Bhavcopy Date Display**
    - **Validates: Requirements 6.3**
    - **Property 18: Processing Console Logs**
    - **Validates: Requirements 5.8, 5.9, 5.10, 5.11**

- [ ] 10. Add error handling and logging
  - [x] 10.1 Implement comprehensive error handling
    - Add try-catch blocks for all component methods
    - Return appropriate HTTP status codes (400, 422, 500, 502)
    - Create user-friendly error messages
    - Implement graceful degradation for partial data
    - _Requirements: 1.4, 1.5, 2.6, 6.4, 8.4_
  
  - [ ]* 10.2 Write property test for error message display
    - **Property 14: Error Message Display**
    - **Validates: Requirements 5.5**

- [ ] 11. Final checkpoint - End-to-end testing
  - [ ]* 11.1 Run all property tests (minimum 100 iterations each)
    - Verify all 16 properties pass
  
  - [ ]* 11.2 Run all unit tests
    - Verify edge cases and error conditions
  
  - [ ]* 11.3 Perform manual testing
    - Test on trading day with live NSE data
    - Test on weekend/holiday with fallback logic
    - Test UI on different browsers (Chrome, Firefox, Safari)
    - Test UI on tablet devices
  
  - [x] 11.4 Final integration check
    - Ensure all components work together seamlessly
    - Verify no disk I/O occurs during processing
    - Check memory usage is within acceptable limits
    - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties with minimum 100 iterations
- Unit tests validate specific examples and edge cases
- All property tests should be tagged with: `# Feature: nse-fo-bhavcopy-processor, Property N: [property text]`
