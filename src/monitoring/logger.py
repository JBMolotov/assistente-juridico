import os
import logging
import time
import json
from datetime import datetime


class Logger:
    """
    Classe para logging de eventos do sistema.
    """

    def __init__(self, log_dir: str = None):
        """
        Inicializa o logger.

        Args:
            log_dir: Diretório para armazenamento de logs
        """
        self.log_dir = log_dir or os.environ.get("LOG_DIR", "./logs")

        # Cria diretório de logs se não existir
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)

        # Configuração do logger
        self.logger = logging.getLogger("assistente_juridico")
        self.logger.setLevel(logging.INFO)

        # Handler para arquivo
        log_file = os.path.join(
            self.log_dir, f"assistente_{datetime.now().strftime('%Y%m%d')}.log"
        )
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)

        # Formatter
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        file_handler.setFormatter(formatter)

        # Adiciona handler ao logger
        self.logger.addHandler(file_handler)

        # Inicia conexão com sistemas de monitoramento (se configurados)
        self._init_monitoring_systems()

    def _init_monitoring_systems(self):
        """
        Inicializa conexões com sistemas de monitoramento externos.
        """
        # Verifica se Prometheus está configurado
        self.use_prometheus = (
            os.environ.get("USE_PROMETHEUS", "false").lower() == "true"
        )
        if self.use_prometheus:
            try:
                from prometheus_client import Counter, Histogram, start_http_server

                # Define métricas
                self.query_counter = Counter(
                    "legal_assistant_queries_total", "Total number of queries processed"
                )
                self.query_latency = Histogram(
                    "legal_assistant_query_latency_seconds",
                    "Time spent processing queries",
                )
                self.error_counter = Counter(
                    "legal_assistant_errors_total", "Total number of errors"
                )

                # Inicia servidor HTTP para métricas Prometheus
                prometheus_port = int(os.environ.get("PROMETHEUS_PORT", 9090))
                start_http_server(prometheus_port)
                self.logger.info(
                    f"Prometheus metrics server started on port {prometheus_port}"
                )
            except ImportError:
                self.use_prometheus = False
                self.logger.warning(
                    "Prometheus client not available. Install with: pip install prometheus-client"
                )

        # Verifica se deve enviar logs para CloudWatch (AWS)
        self.use_cloudwatch = (
            os.environ.get("USE_CLOUDWATCH", "false").lower() == "true"
        )
        if self.use_cloudwatch:
            try:
                import boto3

                self.cloudwatch = boto3.client("logs")
                self.log_group = os.environ.get(
                    "CLOUDWATCH_LOG_GROUP", "/legal-assistant"
                )
                self.log_stream = f"app-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

                # Cria log group e stream se não existirem
                try:
                    self.cloudwatch.create_log_group(logGroupName=self.log_group)
                except:
                    pass

                try:
                    self.cloudwatch.create_log_stream(
                        logGroupName=self.log_group, logStreamName=self.log_stream
                    )
                except:
                    pass

                self.logger.info(
                    f"CloudWatch logging initialized: {self.log_group}/{self.log_stream}"
                )
            except ImportError:
                self.use_cloudwatch = False
                self.logger.warning(
                    "AWS boto3 not available. Install with: pip install boto3"
                )

    def log_query(self, query_data: dict):
        """
        Registra uma consulta.

        Args:
            query_data: Dados da consulta
        """
        query_id = query_data.get("user_id", "") + "-" + str(int(time.time()))
        self.logger.info(f"Query received: {query_id}")

        # Salva dados completos em arquivo JSON
        query_log_file = os.path.join(self.log_dir, "queries", f"{query_id}.json")
        os.makedirs(os.path.dirname(query_log_file), exist_ok=True)

        with open(query_log_file, "w") as f:
            json.dump(query_data, f, ensure_ascii=False, indent=2)

        # Registra no Prometheus (se configurado)
        if hasattr(self, "use_prometheus") and self.use_prometheus:
            self.query_counter.inc()

        # Registra no CloudWatch (se configurado)
        if hasattr(self, "use_cloudwatch") and self.use_cloudwatch:
            try:
                self.cloudwatch.put_log_events(
                    logGroupName=self.log_group,
                    logStreamName=self.log_stream,
                    logEvents=[
                        {
                            "timestamp": int(time.time() * 1000),
                            "message": f"QUERY: {json.dumps(query_data)}",
                        }
                    ],
                )
            except Exception as e:
                self.logger.error(f"Error logging to CloudWatch: {str(e)}")

    def log_response(self, response_data: dict):
        """
        Registra uma resposta.

        Args:
            response_data: Dados da resposta
        """
        self.logger.info(
            f"Response generated in {response_data.get('processing_time', 0):.2f}s with confidence {response_data.get('confidence', 0):.2f}"
        )

        # Registra no Prometheus (se configurado)
        if hasattr(self, "use_prometheus") and self.use_prometheus:
            self.query_latency.observe(response_data.get("processing_time", 0))

        # Registra no CloudWatch (se configurado)
        if hasattr(self, "use_cloudwatch") and self.use_cloudwatch:
            try:
                self.cloudwatch.put_log_events(
                    logGroupName=self.log_group,
                    logStreamName=self.log_stream,
                    logEvents=[
                        {
                            "timestamp": int(time.time() * 1000),
                            "message": f"RESPONSE: confidence={response_data.get('confidence', 0):.2f}, time={response_data.get('processing_time', 0):.2f}s",
                        }
                    ],
                )
            except Exception as e:
                self.logger.error(f"Error logging to CloudWatch: {str(e)}")

    def log_error(self, error_message: str, context: dict = None):
        """
        Registra um erro.

        Args:
            error_message: Mensagem de erro
            context: Contexto adicional do erro
        """
        self.logger.error(f"Error: {error_message}")

        # Registra detalhes adicionais
        if context:
            self.logger.error(f"Error context: {json.dumps(context)}")

        # Registra no Prometheus (se configurado)
        if hasattr(self, "use_prometheus") and self.use_prometheus:
            self.error_counter.inc()

        # Registra no CloudWatch (se configurado)
        if hasattr(self, "use_cloudwatch") and self.use_cloudwatch:
            try:
                self.cloudwatch.put_log_events(
                    logGroupName=self.log_group,
                    logStreamName=self.log_stream,
                    logEvents=[
                        {
                            "timestamp": int(time.time() * 1000),
                            "message": f"ERROR: {error_message}",
                        }
                    ],
                )
            except Exception as e:
                self.logger.error(f"Error logging to CloudWatch: {str(e)}")

    def record_metrics(self, metric_name: str, value: float, tags: dict = None):
        """
        Registra métricas personalizadas.

        Args:
            metric_name: Nome da métrica
            value: Valor da métrica
            tags: Tags adicionais
        """
        self.logger.info(
            f"Metric: {metric_name}={value}"
            + (f", tags={json.dumps(tags)}" if tags else "")
        )

        # Implementação de métricas para outros sistemas de monitoramento pode ser adicionada aqui
        # Por exemplo, DataDog, New Relic, etc.
