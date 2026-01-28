"""
Main Flask application for NSE F&O Bhavcopy Processor.
"""

import logging
import uuid
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional, Dict
from io import BytesIO
from flask import Flask, request, jsonify, send_file, render_template
from flask_cors import CORS
from werkzeug.utils import secure_filename

from app.file_handler import FileHandler, ValidationResult
from app.bhavcopy_fetcher import BhavcopyFetcher, FetchError
from app.data_processor import DataProcessor
from app.excel_generator import ExcelGenerator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('app.log')
    ]
)

logger = logging.getLogger(__name__)


@dataclass
class ProcessingSession:
    """
    Data model for managing processing sessions.
    
    Tracks the state of a user's upload and processing request,
    including symbols, status, results, and error information.
    """
    session_id: str
    symbols: list = field(default_factory=list)
    status: str = "uploaded"  # "uploaded", "processing", "complete", "error"
    created_at: datetime = field(default_factory=datetime.now)
    result_file: Optional[BytesIO] = None
    error_message: Optional[str] = None
    bhavcopy_date: Optional[datetime] = None
    calls_count: int = 0
    puts_count: int = 0
    current_operation: str = ""  # Current processing operation for real-time feedback
    processing_logs: list = field(default_factory=list)  # Log messages for UI console
    file_groups: list = field(default_factory=list)  # Track symbols by uploaded file for separate processing


# In-memory session storage (use Redis for production)
sessions: Dict[str, ProcessingSession] = {}


def create_app():
    """
    Create and configure the Flask application.
    
    Returns:
        Flask: Configured Flask application instance
    """
    import os
    
    # Get the root directory (parent of app directory)
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    template_dir = os.path.join(root_dir, 'templates')
    static_dir = os.path.join(root_dir, 'static')
    
    app = Flask(__name__, 
                template_folder=template_dir,
                static_folder=static_dir)
    
    # Configure CORS
    CORS(app, resources={
        r"/api/*": {
            "origins": "*",
            "methods": ["GET", "POST", "OPTIONS"],
            "allow_headers": ["Content-Type"]
        }
    })
    
    # Application configuration
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
    app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'
    
    logger.info("Flask application created successfully")
    
    # Initialize components
    file_handler = FileHandler()
    
    # API Routes
    
    @app.route('/api/upload', methods=['POST', 'OPTIONS'])
    def upload_symbols():
        """
        Upload endpoint for symbol files.
        
        Accepts .txt or .csv files containing stock symbols.
        Validates file and creates a processing session.
        
        Returns:
            JSON with session_id and symbol_count
        
        HTTP Status Codes:
            200: Success
            400: Bad request (invalid file, empty file, no file)
            500: Internal server error
        
        Requirements:
            - 5.2: Display button to trigger processing
            - 5.3: Display progress indicator
        """
        # Handle CORS preflight
        if request.method == 'OPTIONS':
            return '', 204
        
        try:
            # Check if file is present in request
            if 'file' not in request.files:
                logger.warning("No file in upload request")
                return jsonify({
                    'error': 'No file provided',
                    'message': 'Please select a file to upload'
                }), 400
            
            file = request.files['file']
            
            # Check if filename is empty
            if file.filename == '':
                logger.warning("Empty filename in upload request")
                return jsonify({
                    'error': 'No file selected',
                    'message': 'Please select a file to upload'
                }), 400
            
            # Secure the filename
            filename = secure_filename(file.filename)
            
            # Read file content
            try:
                content = file.read().decode('utf-8')
            except UnicodeDecodeError as e:
                logger.error(f"Failed to decode file content: {str(e)}")
                return jsonify({
                    'error': 'Invalid file encoding',
                    'message': 'File must be UTF-8 encoded text. Please save your file with UTF-8 encoding and try again.'
                }), 400
            
            # Validate file
            validation_result = file_handler.validate_file(filename, content)
            if not validation_result.success:
                logger.warning(f"File validation failed: {validation_result.error_message}")
                return jsonify({
                    'error': 'Invalid file',
                    'message': validation_result.error_message
                }), 400
            
            # Parse symbols
            try:
                symbols = file_handler.parse_symbols(filename, content)
            except ValueError as e:
                logger.error(f"Symbol parsing failed: {str(e)}")
                return jsonify({
                    'error': 'Parsing failed',
                    'message': f'Failed to parse symbols from file: {str(e)}'
                }), 400
            
            if not symbols:
                logger.warning("No valid symbols found in file")
                return jsonify({
                    'error': 'No symbols found',
                    'message': 'The uploaded file does not contain any valid symbols. Please check your file format.'
                }), 400
            
            # Check if there's an existing session to merge with (for multi-file uploads)
            # Look for recent session from same client (within last 5 minutes)
            existing_session = None
            if 'X-Session-Id' in request.headers:
                potential_session_id = request.headers['X-Session-Id']
                if potential_session_id in sessions:
                    existing_session = sessions[potential_session_id]
                    # Merge symbols (remove duplicates)
                    combined_symbols = list(set(existing_session.symbols + symbols))
                    existing_session.symbols = combined_symbols
                    # Track file groups for separate processing
                    existing_session.file_groups.append({
                        'filename': filename,
                        'symbols': symbols
                    })
                    logger.info(f"Merged symbols into existing session {potential_session_id}. Total: {len(combined_symbols)}")
                    
                    return jsonify({
                        'session_id': potential_session_id,
                        'symbol_count': len(combined_symbols),
                        'symbols': combined_symbols[:10],  # Return first 10 symbols for preview
                        'file_count': len(existing_session.file_groups)
                    }), 200
            
            # Create new session
            session_id = str(uuid.uuid4())
            session = ProcessingSession(
                session_id=session_id,
                symbols=symbols,
                status="uploaded",
                file_groups=[{
                    'filename': filename,
                    'symbols': symbols
                }]
            )
            sessions[session_id] = session
            
            logger.info(f"Session {session_id} created with {len(symbols)} symbols")
            
            return jsonify({
                'session_id': session_id,
                'symbol_count': len(symbols),
                'symbols': symbols[:10],  # Return first 10 symbols for preview
                'file_count': 1
            }), 200
            
        except Exception as e:
            logger.error(f"Unexpected error processing upload: {str(e)}", exc_info=True)
            return jsonify({
                'error': 'Upload failed',
                'message': 'An unexpected error occurred while processing your file. Please try again.'
            }), 500
    
    @app.route('/api/process', methods=['POST', 'OPTIONS'])
    def process_bhavcopy():
        """
        Process endpoint to fetch Bhavcopy and generate Excel.
        
        Fetches the latest Bhavcopy, filters by uploaded symbols,
        and generates an Excel file with Call and Put sheets.
        
        Returns:
            Excel file for download
        
        HTTP Status Codes:
            200: Success - returns Excel file
            400: Bad request (missing session_id)
            404: Session not found
            422: Unprocessable entity (no matching data, data processing error)
            500: Internal server error
            502: Bad gateway (NSE fetch error)
        
        Requirements:
            - 5.3: Display progress indicator during processing
            - 5.4: Display download button when complete
        """
        # Handle CORS preflight
        if request.method == 'OPTIONS':
            return '', 204
        
        try:
            # Get session_id from request
            data = request.get_json()
            if not data or 'session_id' not in data:
                logger.warning("No session_id in process request")
                return jsonify({
                    'error': 'Missing session_id',
                    'message': 'Session ID is required to process the request'
                }), 400
            
            session_id = data['session_id']
            output_type = data.get('output_type', 'combined')  # 'combined' or 'separate'
            
            # Check if session exists
            if session_id not in sessions:
                logger.warning(f"Session {session_id} not found")
                return jsonify({
                    'error': 'Invalid session',
                    'message': 'Session not found or expired. Please upload your file again.'
                }), 404
            
            session = sessions[session_id]
            
            # Update session status
            session.status = "processing"
            session.current_operation = "Initializing..."
            session.processing_logs = []
            logger.info(f"Processing session {session_id} with {len(session.symbols)} symbols")
            
            # Initialize components
            fetcher = BhavcopyFetcher()
            processor = DataProcessor()
            generator = ExcelGenerator()
            
            # Fetch latest Bhavcopy
            try:
                session.current_operation = "Fetching from NSE..."
                session.processing_logs.append("🌐 Fetching latest Bhavcopy from NSE...")
                logger.info("Fetching latest Bhavcopy from NSE...")
                zip_content, bhavcopy_date = fetcher.fetch_latest_available()
                session.bhavcopy_date = bhavcopy_date
                session.processing_logs.append(f"✓ Successfully fetched Bhavcopy for {bhavcopy_date.date()}")
                logger.info(f"Successfully fetched Bhavcopy for {bhavcopy_date.date()}")
            except FetchError as e:
                logger.error(f"Fetch error: {str(e)}")
                session.status = "error"
                session.error_message = str(e)
                session.processing_logs.append(f"✗ Failed to fetch Bhavcopy: {str(e)}")
                return jsonify({
                    'error': 'NSE server unavailable',
                    'message': f'Unable to fetch Bhavcopy data from NSE: {str(e)}. Please try again later.'
                }), 502
            
            # Extract CSV from zip
            try:
                session.current_operation = "Extracting data..."
                session.processing_logs.append("📦 Extracting CSV from zip archive...")
                logger.info("Extracting CSV from zip archive...")
                csv_content = processor.unzip_in_memory(zip_content)
                session.processing_logs.append("✓ CSV extracted successfully")
            except ValueError as e:
                logger.error(f"Unzip error: {str(e)}")
                session.status = "error"
                session.error_message = str(e)
                session.processing_logs.append(f"✗ Extraction failed: {str(e)}")
                return jsonify({
                    'error': 'Data extraction failed',
                    'message': f'Failed to extract Bhavcopy data: {str(e)}. The downloaded file may be corrupted.'
                }), 422
            
            # Parse CSV
            try:
                session.current_operation = "Parsing CSV data..."
                session.processing_logs.append("📊 Parsing CSV data...")
                logger.info("Parsing CSV data...")
                df = processor.parse_csv(csv_content)
                session.processing_logs.append(f"✓ Parsed {len(df)} rows from Bhavcopy")
                logger.info(f"Parsed {len(df)} rows from Bhavcopy")
            except ValueError as e:
                logger.error(f"CSV parsing error: {str(e)}")
                session.status = "error"
                session.error_message = str(e)
                session.processing_logs.append(f"✗ Parsing failed: {str(e)}")
                return jsonify({
                    'error': 'Data parsing failed',
                    'message': f'Failed to parse Bhavcopy data: {str(e)}. The file format may be invalid.'
                }), 422
            
            # Filter by symbols
            try:
                session.current_operation = "Filtering data..."
                session.processing_logs.append(f"🔍 Filtering data for {len(session.symbols)} symbols...")
                logger.info(f"Filtering data for {len(session.symbols)} symbols...")
                filtered_df = processor.filter_by_symbols(df, session.symbols)
                session.processing_logs.append(f"✓ Filtered to {len(filtered_df)} matching rows")
                logger.info(f"Filtered to {len(filtered_df)} matching rows")
            except ValueError as e:
                logger.error(f"Filtering error: {str(e)}")
                session.status = "error"
                session.error_message = str(e)
                session.processing_logs.append(f"✗ Filtering failed: {str(e)}")
                return jsonify({
                    'error': 'Data filtering failed',
                    'message': f'Failed to filter data: {str(e)}. The Bhavcopy format may have changed.'
                }), 422
            
            # Check if any data was found
            if filtered_df.empty:
                logger.warning("No matching data found for uploaded symbols")
                session.status = "error"
                session.error_message = "No matching data found for the uploaded symbols"
                session.processing_logs.append("⚠ No matching data found for uploaded symbols")
                return jsonify({
                    'error': 'No data found',
                    'message': f'No matching data found for the uploaded symbols in the Bhavcopy file dated {bhavcopy_date.strftime("%Y-%m-%d")}. Please verify your symbols are correct and traded on NSE F&O.'
                }), 422
            
            # Separate by option type
            try:
                session.current_operation = "Separating options..."
                session.processing_logs.append("🔀 Separating Call and Put options...")
                logger.info("Separating Call and Put options...")
                calls_df, puts_df = processor.separate_by_option_type(filtered_df)
                session.calls_count = len(calls_df)
                session.puts_count = len(puts_df)
                session.processing_logs.append(f"✓ Found {len(calls_df)} Call options and {len(puts_df)} Put options")
                logger.info(f"Found {len(calls_df)} Call options and {len(puts_df)} Put options")
            except ValueError as e:
                logger.error(f"Option separation error: {str(e)}")
                session.status = "error"
                session.error_message = str(e)
                session.processing_logs.append(f"✗ Separation failed: {str(e)}")
                return jsonify({
                    'error': 'Data processing failed',
                    'message': f'Failed to separate option types: {str(e)}. The Bhavcopy format may have changed.'
                }), 422
            
            # Generate Excel
            try:
                session.current_operation = "Cleaning Timestamps..."
                session.processing_logs.append("🧹 Cleaning Timestamps from date columns...")
                logger.info("Generating Excel file...")
                session.current_operation = "Generating Excel..."
                session.processing_logs.append("📄 Generating Excel file...")
                
                if output_type == 'separate' and len(session.file_groups) > 1:
                    # Generate separate Excel files for each uploaded file
                    import zipfile
                    from io import BytesIO as BIO
                    
                    session.processing_logs.append(f"📦 Creating {len(session.file_groups)} separate Excel files...")
                    
                    # Create a zip file containing all Excel files
                    zip_buffer = BIO()
                    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                        for idx, file_group in enumerate(session.file_groups, 1):
                            # Filter data for this file's symbols
                            file_symbols = file_group['symbols']
                            file_filtered_df = filtered_df[filtered_df['SYMBOL'].str.upper().isin([s.upper() for s in file_symbols])]
                            
                            if not file_filtered_df.empty:
                                # Separate by option type
                                file_calls_df = file_filtered_df[file_filtered_df['OPTION_TYP'] == 'CE'].copy()
                                file_puts_df = file_filtered_df[file_filtered_df['OPTION_TYP'] == 'PE'].copy()
                                
                                # Generate Excel for this file
                                excel_file = generator.create_workbook(file_calls_df, file_puts_df)
                                
                                # Add to zip with original filename
                                original_name = file_group['filename'].rsplit('.', 1)[0]  # Remove extension
                                excel_filename = f"{original_name}_bhavcopy_{bhavcopy_date.strftime('%Y%m%d')}.xlsx"
                                zip_file.writestr(excel_filename, excel_file.getvalue())
                                
                                session.processing_logs.append(f"  ✓ Created {excel_filename}")
                    
                    zip_buffer.seek(0)
                    session.result_file = zip_buffer
                    session.processing_logs.append("✓ All Excel files packaged in ZIP")
                    logger.info(f"Created ZIP with {len(session.file_groups)} Excel files")
                    
                    # Update session status
                    session.status = "complete"
                    session.current_operation = "Complete"
                    session.processing_logs.append("🎉 Processing complete! Ready to download ZIP file.")
                    logger.info(f"Session {session_id} completed successfully (separate files)")
                    
                    # Return ZIP file
                    zip_buffer.seek(0)
                    filename = f"bhavcopy_filtered_{bhavcopy_date.strftime('%Y%m%d')}.zip"
                    
                    return send_file(
                        zip_buffer,
                        mimetype='application/zip',
                        as_attachment=True,
                        download_name=filename
                    )
                else:
                    # Generate combined Excel file (original behavior)
                    excel_file = generator.create_workbook(calls_df, puts_df)
                    session.result_file = excel_file
                    session.processing_logs.append("✓ Excel file generated successfully")
                    logger.info("Excel file generated successfully")
                    
                    # Update session status
                    session.status = "complete"
                    session.current_operation = "Complete"
                    session.processing_logs.append("🎉 Processing complete! Ready to download.")
                    logger.info(f"Session {session_id} completed successfully")
                    
                    # Return Excel file
                    excel_file.seek(0)  # Reset pointer
                    filename = f"bhavcopy_filtered_{bhavcopy_date.strftime('%Y%m%d')}.xlsx"
                    
                    return send_file(
                        excel_file,
                        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                        as_attachment=True,
                        download_name=filename
                    )
                    
            except ValueError as e:
                logger.error(f"Excel generation error: {str(e)}")
                session.status = "error"
                session.error_message = str(e)
                session.processing_logs.append(f"✗ Excel generation failed: {str(e)}")
                return jsonify({
                    'error': 'Excel generation failed',
                    'message': f'Failed to create Excel file: {str(e)}. Please try again.'
                }), 500
            
        except Exception as e:
            logger.error(f"Unexpected error during processing: {str(e)}", exc_info=True)
            if session_id in sessions:
                sessions[session_id].status = "error"
                sessions[session_id].error_message = "An unexpected error occurred"
            return jsonify({
                'error': 'Processing failed',
                'message': 'An unexpected error occurred during processing. Please try again or contact support if the issue persists.'
            }), 500
    
    @app.route('/api/status/<session_id>', methods=['GET', 'OPTIONS'])
    def get_status(session_id):
        """
        Status endpoint to check processing progress.
        
        Returns the current status of a processing session.
        
        Args:
            session_id: UUID of the processing session
        
        Returns:
            JSON with status, message, and optional metadata
        
        Requirements:
            - 5.3: Display progress indicator
            - 5.5: Display error messages
        """
        # Handle CORS preflight
        if request.method == 'OPTIONS':
            return '', 204
        
        # Check if session exists
        if session_id not in sessions:
            logger.warning(f"Status check for non-existent session: {session_id}")
            return jsonify({
                'error': 'Invalid session',
                'message': 'Session not found or expired'
            }), 404
        
        session = sessions[session_id]
        
        # Build response
        response = {
            'status': session.status,
            'symbol_count': len(session.symbols),
            'current_operation': session.current_operation,
            'processing_logs': session.processing_logs
        }
        
        # Add status-specific information
        if session.status == "complete":
            response['message'] = 'Processing complete'
            response['bhavcopy_date'] = session.bhavcopy_date.strftime('%Y-%m-%d') if session.bhavcopy_date else None
            response['calls_count'] = session.calls_count
            response['puts_count'] = session.puts_count
        elif session.status == "processing":
            response['message'] = session.current_operation or 'Processing Bhavcopy data...'
        elif session.status == "error":
            response['message'] = session.error_message or 'An error occurred'
            response['error'] = session.error_message
        elif session.status == "uploaded":
            response['message'] = 'Ready to process'
        
        logger.debug(f"Status check for session {session_id}: {session.status}")
        return jsonify(response), 200
    
    # Register analyzer blueprint
    from app.analyzer_routes import analyzer_bp
    app.register_blueprint(analyzer_bp)
    
    # Main routes
    
    @app.route('/')
    def index():
        """Root endpoint - serves the analyzer UI (main app)."""
        return render_template('analyzer.html')
    
    @app.route('/simple')
    def simple():
        """Simple upload workflow (alternative interface)."""
        return render_template('index.html')
    
    @app.route('/health')
    def health():
        """Health check endpoint."""
        return {"status": "healthy", "version": "1.0.0"}
    
    return app


if __name__ == '__main__':
    app = create_app()
    logger.info("Starting Flask development server...")
    app.run(debug=True, host='0.0.0.0', port=5000)
