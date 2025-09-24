from typing import List, Dict, Any, Optional
import time
import os
from langchain.vectorstores import Chroma
from langchain.embeddings import OpenAIEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import TextLoader, PyPDFLoader
from langchain.docstore.document import Document
import logging

# Configuração de logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class DocumentRetriever:
    """
    Classe responsável pela recuperação de documentos relevantes para uma consulta.
    Utiliza um banco de dados vetorial para indexar e buscar documentos.
    """

    def __init__(self, vector_db_path: str = None, embedding_model: str = None):
        """
        Inicializa o recuperador de documentos.

        Args:
            vector_db_path: Caminho para o banco de dados vetorial
            embedding_model: Modelo de embeddings a ser utilizado
        """
        self.vector_db_path = vector_db_path or os.environ.get(
            "VECTOR_DB_PATH", "./data/vector_db"
        )
        embedding_model = embedding_model or os.environ.get(
            "EMBEDDING_MODEL", "text-embedding-ada-002"
        )

        # Verifica se estamos no modo de teste
        api_key = os.environ.get("OPENAI_API_KEY")
        if api_key == "sk-test-key-development-only":
            logger.info("Usando embeddings de teste")
            # No modo de teste, usamos uma classe de embeddings simulada
            from langchain.embeddings import FakeEmbeddings

            self.embeddings = FakeEmbeddings(size=1536)  # OpenAI usa 1536 dimensões
        else:
            # Inicializa o modelo de embeddings real
            self.embeddings = OpenAIEmbeddings(model=embedding_model)

        # Inicializa o banco de dados vetorial se existir
        if os.path.exists(self.vector_db_path):
            self.vector_db = Chroma(
                persist_directory=self.vector_db_path,
                embedding_function=self.embeddings,
            )
            logger.info(f"Vector DB carregado de {self.vector_db_path}")
        else:
            logger.warning(
                f"Vector DB não encontrado em {self.vector_db_path}. Será criado na primeira indexação."
            )
            self.vector_db = None

        # Configuração do divisor de textos
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, chunk_overlap=200, separators=["\n\n", "\n", " ", ""]
        )

    def retrieve(
        self, query: str, context: Dict[str, Any] = None, top_k: int = 5
    ) -> List[Document]:
        """
        Recupera os documentos mais relevantes para uma consulta.

        Args:
            query: Texto da consulta
            context: Contexto adicional para a consulta
            top_k: Número de documentos a serem retornados

        Returns:
            Lista de documentos relevantes
        """
        if not self.vector_db:
            logger.error("Vector DB não inicializado. Execute a indexação primeiro.")
            return []

        try:
            start_time = time.time()

            # Adiciona filtros com base no contexto
            filter_dict = None
            if context and isinstance(context, dict):
                filter_dict = {}

                # Filtros por tipo de documento
                if "doc_type" in context:
                    filter_dict["doc_type"] = context["doc_type"]

                # Filtros por data
                if "date_range" in context:
                    filter_dict["date"] = {
                        "$gte": context["date_range"]["start"],
                        "$lte": context["date_range"]["end"],
                    }

                # Filtros por jurisdição
                if "jurisdiction" in context:
                    filter_dict["jurisdiction"] = context["jurisdiction"]

            # Executa a busca vetorial
            docs_with_scores = self.vector_db.similarity_search_with_score(
                query=query, k=top_k, filter=filter_dict
            )

            # Processa os resultados
            documents = []
            for doc, score in docs_with_scores:
                # Adiciona o score como metadata
                doc.metadata["relevance_score"] = float(score)
                documents.append(doc)

            # Registra tempo de processamento
            processing_time = time.time() - start_time
            logger.info(
                f"Recuperação concluída em {processing_time:.2f}s. Encontrados {len(documents)} documentos relevantes."
            )

            return documents

        except Exception as e:
            logger.error(f"Erro na recuperação de documentos: {str(e)}")
            return []

    def index_documents(
        self, documents_path: str, metadata: Dict[str, Any] = None
    ) -> bool:
        """
        Indexa documentos no banco de dados vetorial.

        Args:
            documents_path: Caminho para os documentos a serem indexados
            metadata: Metadados adicionais para os documentos

        Returns:
            True se a indexação for bem-sucedida, False caso contrário
        """
        try:
            start_time = time.time()
            logger.info(f"Iniciando indexação de documentos em {documents_path}")

            # Lista para armazenar os documentos
            documents = []

            # Carrega documentos com base na extensão
            if os.path.isfile(documents_path):
                if documents_path.endswith(".pdf"):
                    loader = PyPDFLoader(documents_path)
                    documents = loader.load()
                elif documents_path.endswith(".txt"):
                    loader = TextLoader(documents_path)
                    documents = loader.load()
                else:
                    logger.warning(
                        f"Formato de arquivo não suportado: {documents_path}"
                    )
                    return False

            elif os.path.isdir(documents_path):
                # Processa todos os arquivos no diretório
                for root, _, files in os.walk(documents_path):
                    for file in files:
                        file_path = os.path.join(root, file)
                        try:
                            if file.endswith(".pdf"):
                                loader = PyPDFLoader(file_path)
                                documents.extend(loader.load())
                            elif file.endswith(".txt"):
                                loader = TextLoader(file_path)
                                documents.extend(loader.load())
                        except Exception as e:
                            logger.error(f"Erro ao processar {file_path}: {str(e)}")

            if not documents:
                logger.warning("Nenhum documento foi carregado para indexação.")
                return False

            # Divide os documentos em chunks menores
            chunks = self.text_splitter.split_documents(documents)
            logger.info(f"Documentos divididos em {len(chunks)} chunks.")

            # Adiciona metadados extras, se fornecidos
            if metadata:
                for chunk in chunks:
                    chunk.metadata.update(metadata)

            # Inicializa o vector DB se ainda não estiver inicializado
            if self.vector_db is None:
                self.vector_db = Chroma.from_documents(
                    documents=chunks,
                    embedding=self.embeddings,
                    persist_directory=self.vector_db_path,
                )
                self.vector_db.persist()
            else:
                # Adiciona documentos ao vector DB existente
                self.vector_db.add_documents(documents=chunks)
                self.vector_db.persist()

            processing_time = time.time() - start_time
            logger.info(
                f"Indexação concluída em {processing_time:.2f}s. {len(chunks)} chunks indexados."
            )

            return True

        except Exception as e:
            logger.error(f"Erro na indexação de documentos: {str(e)}")
            return False

    def health_check(self) -> str:
        """
        Verifica a saúde do componente.

        Returns:
            Status de saúde: "healthy" ou "unhealthy"
        """
        if self.vector_db:
            try:
                # Tenta fazer uma busca simples para verificar se o DB está funcional
                self.vector_db.similarity_search("teste", k=1)
                return "healthy"
            except Exception as e:
                logger.error(f"Erro no health check: {str(e)}")
                return "unhealthy"
        else:
            return "unhealthy"
