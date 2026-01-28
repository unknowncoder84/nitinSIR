#!/usr/bin/env python
"""
Quick start script for NSE F&O Bhavcopy Processor.
"""

from app.main import create_app

if __name__ == '__main__':
    app = create_app()
    print("\n" + "="*60)
    print("NSE F&O Bhavcopy Processor")
    print("="*60)
    print("Server running at: http://localhost:5000")
    print("Health check: http://localhost:5000/health")
    print("Press CTRL+C to stop the server")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
