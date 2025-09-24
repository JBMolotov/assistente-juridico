FROM python:3.10-slim

# Defina argumentos de construção
ARG APP_USER=appuser
ARG APP_DIR=/app

# Instale dependências do sistema e tesseract para OCR
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    tesseract-ocr \
    tesseract-ocr-por \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Crie um usuário não-root para executar a aplicação
RUN groupadd -r ${APP_USER} && useradd -r -g ${APP_USER} ${APP_USER}

# Crie e defina o diretório de trabalho
RUN mkdir -p ${APP_DIR} && chown -R ${APP_USER}:${APP_USER} ${APP_DIR}
WORKDIR ${APP_DIR}

# Copie os arquivos de dependências primeiro para aproveitar o cache do Docker
COPY --chown=${APP_USER}:${APP_USER} requirements.txt ${APP_DIR}/

# Instale as dependências Python
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copie o código da aplicação
COPY --chown=${APP_USER}:${APP_USER} . ${APP_DIR}/

# Crie diretórios necessários
RUN mkdir -p ${APP_DIR}/data/input && \
    mkdir -p ${APP_DIR}/data/processed && \
    mkdir -p ${APP_DIR}/data/vector_db && \
    mkdir -p ${APP_DIR}/logs && \
    chown -R ${APP_USER}:${APP_USER} ${APP_DIR}/data ${APP_DIR}/logs

# Troque para o usuário não-root
USER ${APP_USER}

# Exponha a porta da API
EXPOSE 8000

# Exponha a porta da interface web
EXPOSE 8501

# Exponha a porta do Prometheus para métricas (opcional)
EXPOSE 9090

# Comando para iniciar a API
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
