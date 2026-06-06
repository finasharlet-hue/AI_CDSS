"""
Subprocess wrapper for PDF generation.
This script is called by rag_integration.py to avoid module import issues.
"""
import sys
import json
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Error: config file required", file=sys.stderr)
        sys.exit(1)
    
    config_file = sys.argv[1]
    
    with open(config_file, 'r') as f:
        config = json.load(f)
    
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            HRFlowable, PageBreak
        )
        from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
        from reportlab.platypus import Flowable
        from reportlab.graphics.barcode import code128
        import math
        from datetime import datetime
        import io
        import os
        
        Generate_PDF_REport = __import__('Generate_PDF_REport')
        
        pdf_path = Generate_PDF_REport.generate_report(
            disease_outputs=config['disease_outputs'],
            output_path=config['output_path'],
            patient_info=config['patient_info'],
            disease_names=config.get('disease_names')
        )
        
        print(f"PDF generated: {pdf_path}")
        sys.exit(0)
        
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)