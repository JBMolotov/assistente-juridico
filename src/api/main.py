from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
import os
import sys

# Adiciona o diretório raiz ao path para importação de módulos
sys.path.append(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

from src.rag.retriever import DocumentRetriever
from src.llm.generator import ResponseGenerator
from src.monitoring.logger import Logger


# Modelos de dados
class Query(BaseModel):
    text: str
    user_id: str = None
    context: Dict[str, Any] = None


class Document(BaseModel):
    id: str
    title: str
    content: str
    source: str
    metadata: Dict[str, Any] = None


class Response(BaseModel):
    answer: str
    documents: List[Document]
    confidence: float
    processing_time: float


# Inicialização da API
app = FastAPI(
    title="Assistente Jurídico API",
    description="API para assistente jurídico baseado em IA",
    version="0.1.0",
)

# CORS para permitir acesso da interface web
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção, especificar origens permitidas
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Componentes do sistema
retriever = DocumentRetriever()
generator = ResponseGenerator()
logger = Logger()


@app.get("/")
async def root():
    return {"message": "Assistente Jurídico API"}


@app.post("/query", response_model=Response)
async def process_query(query: Query):
    """
    Processa uma consulta jurídica e retorna uma resposta gerada com documentos relevantes.
    """
    try:
        # Registra a consulta
        logger.log_query(query.dict())

        # Recupera documentos relevantes
        retrieved_docs = retriever.retrieve(query.text, query.context)

        # Gera resposta
        start_time = time.time()
        answer, confidence = generator.generate(query.text, retrieved_docs)
        processing_time = time.time() - start_time

        # Prepara documentos para a resposta
        documents = [
            Document(
                id=doc.id,
                title=doc.title,
                content=(
                    doc.content[:500] + "..." if len(doc.content) > 500 else doc.content
                ),
                source=doc.source,
                metadata=doc.metadata,
            )
            for doc in retrieved_docs
        ]

        # Cria resposta
        response = Response(
            answer=answer,
            documents=documents,
            confidence=confidence,
            processing_time=processing_time,
        )

        # Registra a resposta
        logger.log_response(response.dict())

        return response

    except Exception as e:
        logger.log_error(str(e), query.dict())
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """
    Verifica a saúde da API e seus componentes.
    """
    status = {
        "api": "healthy",
        "retriever": retriever.health_check(),
        "generator": generator.health_check(),
    }

    if all(component == "healthy" for component in status.values()):
        return status
    else:
        return HTTPException(status_code=500, detail=status)


# Inicialização
import time
import uvicorn

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
