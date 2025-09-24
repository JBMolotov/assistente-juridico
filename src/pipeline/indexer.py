import os
import logging
import glob
import pandas as pd
from typing import List, Dict, Any, Optional
import time
from datetime import datetime

# Configuração de logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class DataPipeline:
    """
    Pipeline para coleta, processamento e indexação de documentos legais.
    """

    def __init__(
        self, input_dir: str = None, output_dir: str = None, temp_dir: str = None
    ):
        """
        Inicializa o pipeline de dados.

        Args:
            input_dir: Diretório de entrada para novos documentos
            output_dir: Diretório de saída para documentos processados
            temp_dir: Diretório temporário para processamento
        """
        self.input_dir = input_dir or os.environ.get("DATA_INPUT_DIR", "./data/input")
        self.output_dir = output_dir or os.environ.get(
            "DATA_OUTPUT_DIR", "./data/processed"
        )
        self.temp_dir = temp_dir or os.environ.get("DATA_TEMP_DIR", "./data/temp")

        # Cria diretórios se não existirem
        for directory in [self.input_dir, self.output_dir, self.temp_dir]:
            if not os.path.exists(directory):
                os.makedirs(directory)

        # Inicializa as ferramentas de processamento
        self._init_tools()

        logger.info(
            f"Pipeline de dados inicializado. Input: {self.input_dir}, Output: {self.output_dir}"
        )

    def _init_tools(self):
        """
        Inicializa as ferramentas de processamento de documentos.
        """
        # OCR para documentos escaneados (se disponível)
        try:
            import pytesseract
            from PIL import Image

            self.ocr_enabled = True
            logger.info("OCR inicializado com pytesseract")
        except ImportError:
            logger.warning(
                "Pytesseract não encontrado. OCR desabilitado. Instale com: pip install pytesseract pillow"
            )
            self.ocr_enabled = False

        # Carrega dicionário de termos jurídicos para normalização
        try:
            self.legal_terms = {}
            if os.path.exists("./data/legal_dictionary.csv"):
                df = pd.read_csv("./data/legal_dictionary.csv")
                self.legal_terms = dict(zip(df["termo"], df["normalizacao"]))
                logger.info(
                    f"Dicionário de termos jurídicos carregado com {len(self.legal_terms)} termos"
                )
        except Exception as e:
            logger.warning(f"Erro ao carregar dicionário de termos: {str(e)}")

    def run_pipeline(self) -> Dict[str, Any]:
        """
        Executa o pipeline completo: coleta, processamento e indexação.

        Returns:
            Relatório do processamento
        """
        start_time = time.time()

        # Coleta novos documentos
        new_documents = self.collect_documents()

        if not new_documents:
            logger.info("Nenhum novo documento encontrado para processamento")
            return {"status": "success", "documents_processed": 0, "time": 0}

        # Processa os documentos
        processed_documents = self.process_documents(new_documents)

        # Atualiza o índice
        indexed_count = self.update_index(processed_documents)

        # Prepara relatório
        processing_time = time.time() - start_time
        report = {
            "status": "success",
            "documents_processed": indexed_count,
            "time": processing_time,
            "timestamp": datetime.now().isoformat(),
        }

        logger.info(
            f"Pipeline concluído: {indexed_count} documentos processados em {processing_time:.2f}s"
        )
        return report

    def collect_documents(self) -> List[Dict[str, Any]]:
        """
        Coleta novos documentos do diretório de entrada.

        Returns:
            Lista de documentos coletados com metadados
        """
        documents = []

        # Busca arquivos por tipo
        pdf_files = glob.glob(os.path.join(self.input_dir, "**/*.pdf"), recursive=True)
        txt_files = glob.glob(os.path.join(self.input_dir, "**/*.txt"), recursive=True)
        image_files = []

        if self.ocr_enabled:
            image_files = []
            for ext in ["jpg", "jpeg", "png", "tiff", "tif"]:
                image_files.extend(
                    glob.glob(
                        os.path.join(self.input_dir, f"**/*.{ext}"), recursive=True
                    )
                )

        all_files = pdf_files + txt_files + image_files

        # Processa arquivos encontrados
        for file_path in all_files:
            # Verifica se o arquivo já foi processado
            output_path = os.path.join(
                self.output_dir,
                os.path.relpath(file_path, self.input_dir) + ".processed",
            )

            if os.path.exists(output_path):
                logger.debug(f"Arquivo já processado: {file_path}")
                continue

            # Extrai metadados básicos
            file_name = os.path.basename(file_path)
            file_type = os.path.splitext(file_name)[1].lower()
            file_size = os.path.getsize(file_path)
            mod_time = os.path.getmtime(file_path)

            # Adiciona à lista de documentos
            documents.append(
                {
                    "path": file_path,
                    "name": file_name,
                    "type": file_type,
                    "size": file_size,
                    "modified": datetime.fromtimestamp(mod_time).isoformat(),
                    "metadata": self._extract_metadata(file_path),
                }
            )

        logger.info(f"Coletados {len(documents)} novos documentos para processamento")
        return documents

    def _extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """
        Extrai metadados de um arquivo.

        Args:
            file_path: Caminho do arquivo

        Returns:
            Dicionário com metadados
        """
        metadata = {}

        try:
            # Extração de metadados por tipo de arquivo
            if file_path.endswith(".pdf"):
                try:
                    import PyPDF2

                    with open(file_path, "rb") as f:
                        reader = PyPDF2.PdfReader(f)
                        if reader.metadata:
                            for key in reader.metadata:
                                metadata[key] = reader.metadata[key]
                        metadata["pages"] = len(reader.pages)
                except ImportError:
                    logger.warning("PyPDF2 não encontrado. Metadados de PDF limitados.")
                    metadata["pages"] = 0

            # Tenta extrair data do documento a partir do nome ou caminho
            # Implementação básica - em um sistema real, seria mais sofisticado
            import re

            # Busca padrões de data no caminho do arquivo
            date_patterns = [
                r"(\d{4})[-_/](\d{2})[-_/](\d{2})",  # YYYY-MM-DD
                r"(\d{2})[-_/](\d{2})[-_/](\d{4})",  # DD-MM-YYYY
            ]

            for pattern in date_patterns:
                match = re.search(pattern, file_path)
                if match:
                    try:
                        if len(match.group(1)) == 4:  # YYYY-MM-DD
                            year, month, day = match.groups()
                        else:  # DD-MM-YYYY
                            day, month, year = match.groups()

                        doc_date = datetime(int(year), int(month), int(day))
                        metadata["date"] = doc_date.isoformat().split("T")[0]
                        break
                    except:
                        pass

            # Tenta extrair tipo de documento (lei, decreto, etc.)
            doc_type_patterns = {
                r"lei": "lei",
                r"decreto": "decreto",
                r"resolução|resolucao": "resolucao",
                r"portaria": "portaria",
                r"decisão|decisao": "decisao",
                r"acórdão|acordao": "acordao",
                r"jurisprudência|jurisprudencia": "jurisprudencia",
                r"sentença|sentenca": "sentenca",
            }

            for pattern, doc_type in doc_type_patterns.items():
                if re.search(pattern, file_path.lower()):
                    metadata["doc_type"] = doc_type
                    break

        except Exception as e:
            logger.warning(f"Erro ao extrair metadados de {file_path}: {str(e)}")

        return metadata

    def process_documents(
        self, documents: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Processa documentos: extração de texto, limpeza, normalização.

        Args:
            documents: Lista de documentos a processar

        Returns:
            Lista de documentos processados
        """
        processed_docs = []

        for doc in documents:
            try:
                # Extrai texto do documento
                text = self._extract_text(doc["path"])

                if not text:
                    logger.warning(f"Não foi possível extrair texto de {doc['path']}")
                    continue

                # Limpa e normaliza o texto
                text = self._clean_text(text)

                # Cria documento processado
                processed_doc = {
                    **doc,
                    "text": text,
                    "processed_date": datetime.now().isoformat(),
                }

                # Salva o documento processado
                self._save_processed_document(processed_doc)

                processed_docs.append(processed_doc)

            except Exception as e:
                logger.error(f"Erro ao processar documento {doc['path']}: {str(e)}")

        logger.info(f"Processados {len(processed_docs)} documentos")
        return processed_docs

    def _extract_text(self, file_path: str) -> Optional[str]:
        """
        Extrai texto de um arquivo.

        Args:
            file_path: Caminho do arquivo

        Returns:
            Texto extraído ou None se falhar
        """
        try:
            # Extração por tipo de arquivo
            if file_path.lower().endswith(".pdf"):
                try:
                    import PyPDF2

                    text = ""
                    with open(file_path, "rb") as f:
                        reader = PyPDF2.PdfReader(f)
                        for page_num in range(len(reader.pages)):
                            text += reader.pages[page_num].extract_text() + "\n\n"
                    return text
                except ImportError:
                    logger.warning("PyPDF2 não encontrado para extração de PDF.")
                    return None

            elif file_path.lower().endswith(".txt"):
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    return f.read()

            elif self.ocr_enabled and any(
                file_path.lower().endswith(ext)
                for ext in [".jpg", ".jpeg", ".png", ".tif", ".tiff"]
            ):
                import pytesseract
                from PIL import Image

                # Usa OCR para extrair texto de imagens
                img = Image.open(file_path)
                text = pytesseract.image_to_string(img, lang="por")
                return text

            else:
                logger.warning(f"Formato de arquivo não suportado: {file_path}")
                return None

        except Exception as e:
            logger.error(f"Erro ao extrair texto de {file_path}: {str(e)}")
            return None

    def _clean_text(self, text: str) -> str:
        """
        Limpa e normaliza texto.

        Args:
            text: Texto a ser limpo

        Returns:
            Texto limpo e normalizado
        """
        if not text:
            return ""

        # Normalização básica
        # Em um sistema real, isso seria muito mais sofisticado

        # Remove espaços extras
        text = " ".join(text.split())

        # Normaliza quebras de linha
        text = text.replace("\r\n", "\n").replace("\r", "\n")

        # Normaliza termos jurídicos (se dicionário disponível)
        if hasattr(self, "legal_terms") and self.legal_terms:
            for term, norm in self.legal_terms.items():
                text = text.replace(term, norm)

        return text

    def _save_processed_document(self, doc: Dict[str, Any]):
        """
        Salva documento processado.

        Args:
            doc: Documento processado
        """
        # Cria caminho relativo para manter estrutura
        rel_path = os.path.relpath(doc["path"], self.input_dir)
        output_path = os.path.join(self.output_dir, rel_path + ".processed")

        # Cria diretório se não existir
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Salva documento em formato JSON
        import json

        with open(output_path, "w", encoding="utf-8") as f:
            # Remove o texto completo para economizar espaço
            doc_to_save = doc.copy()
            if len(doc_to_save.get("text", "")) > 1000:
                doc_to_save["text"] = doc_to_save["text"][:1000] + "..."

            json.dump(doc_to_save, f, ensure_ascii=False, indent=2)

        # Salva o texto completo separadamente
        if doc.get("text"):
            text_path = output_path + ".txt"
            with open(text_path, "w", encoding="utf-8") as f:
                f.write(doc["text"])

    def update_index(self, documents: List[Dict[str, Any]]) -> int:
        """
        Atualiza o índice com os documentos processados.

        Args:
            documents: Lista de documentos processados

        Returns:
            Número de documentos indexados
        """
        if not documents:
            return 0

        # Em um sistema real, aqui chamaria o componente de RAG para indexar
        # Para este exemplo, simulamos uma chamada ao indexador

        try:
            # Importa o módulo de recuperação
            import sys

            sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            from rag.retriever import DocumentRetriever

            # Inicializa o recuperador/indexador
            retriever = DocumentRetriever()

            indexed_count = 0

            # Indexa cada documento
            for doc in documents:
                # Recupera o caminho do texto completo
                rel_path = os.path.relpath(doc["path"], self.input_dir)
                text_path = os.path.join(self.output_dir, rel_path + ".processed.txt")

                if not os.path.exists(text_path):
                    logger.warning(
                        f"Arquivo de texto não encontrado para indexação: {text_path}"
                    )
                    continue

                # Indexa o documento
                success = retriever.index_documents(
                    text_path, metadata=doc.get("metadata", {})
                )

                if success:
                    indexed_count += 1

            return indexed_count

        except Exception as e:
            logger.error(f"Erro ao atualizar índice: {str(e)}")
            return 0


# Função para execução do pipeline
def run_pipeline():
    """
    Executa o pipeline de dados.
    """
    pipeline = DataPipeline()
    return pipeline.run_pipeline()


# Execução direta
if __name__ == "__main__":
    run_pipeline()
