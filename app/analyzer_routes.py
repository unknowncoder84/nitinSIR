"""
API Routes for NSE Bhavcopy Analyzer
Manual upload workflow with column selection and preview
"""

import logging
from flask import Blueprint, request, jsonify, send_file
from werkzeug.utils import secure_filename
from app.bhavcopy_analyzer import BhavcopyAnalyzer

logger = logging.getLogger(__name__)

# Create Blueprint
analyzer_bp = Blueprint('analyzer', __name__, url_prefix='/api/analyzer')

# Store analyzer instances per session (in production, use Redis)
analyzer_sessions = {}


@analyzer_bp.route('/upload', methods=['POST'])
def upload_bhavcopy():
    """
    STEP 1: Upload bhavcopy file (CSV or ZIP)
    
    Returns:
        - session_id
        - available columns (mandatory + optional)
        - row count
    """
    try:
        # Check file
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'message': '❌ No file provided'
            }), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': '❌ No file selected'
            }), 400
        
        # Read file
        filename = secure_filename(file.filename)
        file_content = file.read()
        
        # Create analyzer instance
        analyzer = BhavcopyAnalyzer()
        
        # Validate and load
        success, message, df = analyzer.validate_and_load_file(file_content, filename)
        
        if not success:
            return jsonify({
                'success': False,
                'message': message
            }), 400
        
        # Generate session ID
        import uuid
        session_id = str(uuid.uuid4())
        analyzer_sessions[session_id] = analyzer
        
        # Get available columns
        columns = analyzer.get_available_columns()
        
        return jsonify({
            'success': True,
            'message': message,
            'session_id': session_id,
            'row_count': len(df),
            'columns': columns
        }), 200
        
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'❌ Error: {str(e)}'
        }), 500


@analyzer_bp.route('/validate-selection', methods=['POST'])
def validate_selection():
    """
    STEP 2: Validate column selection
    
    Request:
        - session_id
        - selected_columns (list of optional column names)
    
    Returns:
        - validation result
    """
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        selected_columns = data.get('selected_columns', [])
        
        if not session_id or session_id not in analyzer_sessions:
            return jsonify({
                'success': False,
                'message': '❌ Invalid session'
            }), 404
        
        analyzer = analyzer_sessions[session_id]
        
        # Validate selection
        valid, message = analyzer.validate_column_selection(selected_columns)
        
        return jsonify({
            'success': valid,
            'message': message
        }), 200 if valid else 400
        
    except Exception as e:
        logger.error(f"Validation error: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'❌ Error: {str(e)}'
        }), 500


@analyzer_bp.route('/preview', methods=['POST'])
def preview_data():
    """
    STEP 3: Filter, sort, and preview data
    
    Request:
        - session_id
        - selected_columns
        - sort_by (optional)
        - sort_order ('asc' or 'desc')
    
    Returns:
        - preview data (first 100 rows)
        - total row count
    """
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        selected_columns = data.get('selected_columns', [])
        sort_by = data.get('sort_by')
        sort_order = data.get('sort_order', 'asc')
        
        if not session_id or session_id not in analyzer_sessions:
            return jsonify({
                'success': False,
                'message': '❌ Invalid session'
            }), 404
        
        analyzer = analyzer_sessions[session_id]
        
        # Filter and preview
        success, message, preview_df = analyzer.filter_and_preview(
            selected_columns,
            sort_by,
            sort_order
        )
        
        if not success:
            return jsonify({
                'success': False,
                'message': message
            }), 400
        
        # Convert to JSON (first 100 rows for preview)
        preview_data = preview_df.head(100).to_dict(orient='records')
        
        # Store full dataframe for export
        analyzer_sessions[f"{session_id}_preview"] = preview_df
        
        return jsonify({
            'success': True,
            'message': message,
            'preview': preview_data,
            'total_rows': len(preview_df),
            'columns': list(preview_df.columns)
        }), 200
        
    except Exception as e:
        logger.error(f"Preview error: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'❌ Error: {str(e)}'
        }), 500


@analyzer_bp.route('/export', methods=['POST'])
def export_excel():
    """
    STEP 4: Export preview data to Excel
    
    Request:
        - session_id
    
    Returns:
        - Excel file download
    """
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        
        if not session_id or session_id not in analyzer_sessions:
            return jsonify({
                'success': False,
                'message': '❌ Invalid session'
            }), 404
        
        # Get preview dataframe
        preview_key = f"{session_id}_preview"
        if preview_key not in analyzer_sessions:
            return jsonify({
                'success': False,
                'message': '❌ Nothing to export. Please preview data first.'
            }), 400
        
        analyzer = analyzer_sessions[session_id]
        preview_df = analyzer_sessions[preview_key]
        
        # Export to Excel
        success, message, excel_buffer = analyzer.export_to_excel(preview_df)
        
        if not success:
            return jsonify({
                'success': False,
                'message': message
            }), 400
        
        # Generate filename
        from datetime import datetime
        filename = f"NSE_Bhavcopy_Filtered_{datetime.now().strftime('%Y%m%d')}.xlsx"
        
        return send_file(
            excel_buffer,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        logger.error(f"Export error: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'❌ Error: {str(e)}'
        }), 500


@analyzer_bp.route('/clear-session', methods=['POST'])
def clear_session():
    """Clear analyzer session"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        
        if session_id in analyzer_sessions:
            del analyzer_sessions[session_id]
        
        preview_key = f"{session_id}_preview"
        if preview_key in analyzer_sessions:
            del analyzer_sessions[preview_key]
        
        return jsonify({
            'success': True,
            'message': 'Session cleared'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500
