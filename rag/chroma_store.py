import os
from langchain_community.vectorstores import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import config

class RAGPipeline:
    def __init__(self, config_name="default"):
        self.config = config[config_name]
        self.persist_directory = self.config.CHROMA_DB_DIR
        
        # We will use Gemini's embedding model
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-2",
            google_api_key=self.config.GEMINI_API_KEY
        )
        
        # Initialize or load Chroma DB
        self.vector_db = Chroma(
            persist_directory=self.persist_directory,
            embedding_function=self.embeddings
        )

    def load_documents_from_folder(self, folder_path="knowledge_base"):
        """Load all PDFs from the knowledge_base folder, chunk them, and store in ChromaDB."""
        if not os.path.exists(folder_path):
            os.makedirs(folder_path)
            print(f"Created {folder_path}. Please place company policy PDFs inside.")
            return

        documents = []
        for file in os.listdir(folder_path):
            if file.endswith('.pdf'):
                file_path = os.path.join(folder_path, file)
                loader = PyPDFLoader(file_path)
                documents.extend(loader.load())
        
        if not documents:
            print("No PDF documents found in the knowledge base folder.")
            return
            
        # Split text into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len
        )
        chunks = text_splitter.split_documents(documents)
        
        # Store in ChromaDB
        self.vector_db.add_documents(chunks)
        self.vector_db.persist()
        print(f"Successfully loaded and vectorized {len(chunks)} document chunks.")

    def retrieve_policies(self, query, k=3):
        """Retrieve top k relevant chunks for a given query."""
        results = self.vector_db.similarity_search(query, k=k)
        context = "\n\n".join([doc.page_content for doc in results])
        return context

# Quick stub to load docs if run directly
if __name__ == "__main__":
    rag = RAGPipeline()
    rag.load_documents_from_folder()
