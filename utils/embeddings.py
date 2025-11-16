from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

class EmbeddingManager:
    def __init__(self, model_name='all-MiniLM-L6-v2'):
        """
        Initialize embedding manager with sentence transformer model
        
        Args:
            model_name: Name of the sentence transformer model
        """
        print(f"Loading embedding model: {model_name}...")
        self.model = SentenceTransformer(model_name)
        self.index = None
        self.chunks = []
        self.dimension = 384  # Embedding dimension for all-MiniLM-L6-v2
    
    def create_index(self, text_chunks):
        """
        Create FAISS index from text chunks
        
        Args:
            text_chunks: List of text chunks to index
        """
        print(f"Creating embeddings for {len(text_chunks)} chunks...")
        self.chunks = text_chunks
        
        # Generate embeddings
        embeddings = self.model.encode(
            text_chunks,
            normalize_embeddings=True,
            show_progress_bar=True
        )
        
        # Create FAISS index
        self.index = faiss.IndexFlatIP(self.dimension)  # Inner product for cosine similarity
        self.index.add(embeddings.astype('float32'))
        
        print(f"FAISS index created with {self.index.ntotal} vectors")
    
    def search(self, query, k=5):
        """
        Search for most relevant chunks
        
        Args:
            query: Search query
            k: Number of results to return
            
        Returns:
            List of relevant text chunks
        """
        if self.index is None:
            raise Exception("Index not created. Please upload PDFs first.")
        
        # Generate query embedding
        query_embedding = self.model.encode(
            [query],
            normalize_embeddings=True
        )
        
        # Search FAISS index
        distances, indices = self.index.search(
            query_embedding.astype('float32'),
            min(k, len(self.chunks))
        )
        
        # Return relevant chunks
        relevant_chunks = [self.chunks[idx] for idx in indices[0]]
        
        return relevant_chunks
