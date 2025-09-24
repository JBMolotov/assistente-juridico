import os
import sys
from dotenv import load_dotenv

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()

# Adiciona o diretório raiz ao path para importação de módulos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Importa componentes necessários
from src.api.main import app
from src.rag.retriever import DocumentRetriever
from src.llm.generator import ResponseGenerator
from src.monitoring.logger import Logger
from src.pipeline.indexer import DataPipeline


def init_environment():
    """
    Inicializa o ambiente de desenvolvimento com dados de exemplo.
    """
    print("Inicializando ambiente de desenvolvimento...")

    # Verifica se as variáveis de ambiente necessárias estão configuradas
    missing_vars = []
    for var in [
        "OPENAI_API_KEY",
        "VECTOR_DB_PATH",
        "DATA_INPUT_DIR",
        "DATA_OUTPUT_DIR",
    ]:
        if not os.environ.get(var):
            missing_vars.append(var)

    if missing_vars:
        print(
            f"ERRO: As seguintes variáveis de ambiente não estão configuradas: {', '.join(missing_vars)}"
        )
        print(
            "Por favor, copie o arquivo .env.example para .env e preencha com seus valores."
        )
        return

    # Cria diretórios necessários
    for dir_path in [
        os.environ.get("VECTOR_DB_PATH"),
        os.environ.get("DATA_INPUT_DIR"),
        os.environ.get("DATA_OUTPUT_DIR"),
        os.environ.get("LOG_DIR", "./logs"),
    ]:
        if dir_path and not os.path.exists(dir_path):
            os.makedirs(dir_path)
            print(f"Criado diretório: {dir_path}")

    print("\nAmbiente inicializado com sucesso!\n")
    print("Para executar o sistema:")
    print("1. API: uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000")
    print(
        "2. UI: streamlit run src/ui/app.py --server.port=8501 --server.address=0.0.0.0"
    )
    print("3. Indexador: python src/pipeline/indexer.py")
    print(
        "\nOu utilize as configurações de lançamento do VS Code no menu de depuração."
    )


if __name__ == "__main__":
    init_environment()
