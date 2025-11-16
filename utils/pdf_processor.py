import fitz  # PyMuPDF
import re

class PDFProcessor:
    def __init__(self, chunk_size=500, overlap=50):
        """
        Initialize PDF processor
        
        Args:
            chunk_size: Number of characters per chunk
            overlap: Number of characters to overlap between chunks
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def process_pdf(self, filepath):
        """
        Extract and chunk text from PDF
        
        Args:
            filepath: Path to PDF file
            
        Returns:
            List of text chunks
        """
        try:
            doc = fitz.open(filepath)
            full_text = []
            
            # Extract text from each page
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text("text")
                
                # Clean and preprocess text
                text = self._clean_text(text)
                
                if text.strip():
                    full_text.append(text)
            
            doc.close()
            
            # Combine all text and create chunks
            combined_text = "\n\n".join(full_text)
            chunks = self._create_chunks(combined_text)
            
            return chunks
        
        except Exception as e:
            raise Exception(f"Error processing PDF: {str(e)}")
    
    def _clean_text(self, text):
        """Clean and normalize extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep punctuation
        text = re.sub(r'[^\w\s.,!?;:()\-\'"]+', '', text)
        
        return text.strip()
    
    def _create_chunks(self, text):
        """
        Split text into overlapping chunks
        
        Args:
            text: Full text to chunk
            
        Returns:
            List of text chunks
        """
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + self.chunk_size
            
            # Try to break at sentence boundary
            if end < text_length:
                # Look for sentence ending
                chunk_text = text[start:end]
                last_period = max(
                    chunk_text.rfind('. '),
                    chunk_text.rfind('! '),
                    chunk_text.rfind('? ')
                )
                
                if last_period > self.chunk_size * 0.5:  # At least 50% of chunk
                    end = start + last_period + 1
            
            chunk = text[start:end].strip()
            
            if chunk:
                chunks.append(chunk)
            
            # Move to next chunk with overlap
            start = end - self.overlap
        
        return chunks
