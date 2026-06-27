import fitz  # PyMuPDF
import pdfplumber
import os

class ResumeParser:
    def __init__(self):
        pass

    def extract_text_pymupdf(self, filepath):
        """Extract text from PDF using PyMuPDF (fastest)."""
        text = ""
        try:
            doc = fitz.open(filepath)
            for page in doc:
                text += page.get_text("text") + "\n"
        except Exception as e:
            print(f"Error extracting text with PyMuPDF: {e}")
        return text.strip()

    def extract_text_pdfplumber(self, filepath):
        """Extract text from PDF using pdfplumber (better for complex layouts)."""
        text = ""
        try:
            with pdfplumber.open(filepath) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            print(f"Error extracting text with pdfplumber: {e}")
        return text.strip()

    def parse_resume(self, filepath):
        """Primary method to extract text from a resume file."""
        if not os.path.exists(filepath):
            return "File not found."
            
        ext = filepath.lower().split('.')[-1]
        
        if ext == 'pdf':
            # Try PyMuPDF first, fallback to pdfplumber if text is suspiciously empty
            text = self.extract_text_pymupdf(filepath)
            if len(text) < 50:
                text = self.extract_text_pdfplumber(filepath)
            return text
        elif ext == 'docx':
            # To handle docx properly we might need python-docx, but we'll leave a stub or handle raw
            # For this project scope, we will mostly focus on PDF, but here is a stub.
            return "DOCX extraction not implemented yet."
        else:
            return "Unsupported file format."
