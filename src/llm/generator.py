from typing import List, Dict, Any, Tuple
import os
import time
import logging
import json

# Configuração de logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class ResponseGenerator:
    """
    Classe responsável por gerar respostas usando um modelo de linguagem (LLM)
    com base na consulta do usuário e nos documentos recuperados.
    """

    def __init__(self, model_name: str = None, temperature: float = 0.3):
        """
        Inicializa o gerador de respostas.

        Args:
            model_name: Nome do modelo LLM a ser utilizado
            temperature: Temperatura para geração de texto (controla criatividade)
        """
        self.model_name = model_name or os.environ.get("LLM_MODEL", "gpt-4-turbo")
        self.temperature = temperature
        self.api_key = os.environ.get("OPENAI_API_KEY")

        if not self.api_key:
            logger.warning(
                "OPENAI_API_KEY não encontrada. Configure a variável de ambiente."
            )

        # Inicializa o cliente de LLM (neste caso, OpenAI)
        try:
            from openai import OpenAI

            self.client = OpenAI(api_key=self.api_key)
            logger.info(f"Cliente LLM inicializado com modelo {self.model_name}")
        except ImportError:
            logger.error("Falha ao importar OpenAI. Instale com: pip install openai")
            self.client = None
        except Exception as e:
            logger.error(f"Erro ao inicializar cliente LLM: {str(e)}")
            self.client = None

    def generate(self, query: str, documents: List[Any]) -> Tuple[str, float]:
        """
        Gera uma resposta para a consulta com base nos documentos recuperados.

        Args:
            query: Consulta do usuário
            documents: Lista de documentos recuperados

        Returns:
            Tupla com (resposta_gerada, score_confiança)
        """
        # Verificar se estamos em modo de teste
        if self.api_key == "sk-test-key-development-only":
            logger.info("Usando modo de teste para geração de resposta")
            context = self._prepare_context(documents)
            answer = self._generate_test_response(query, context)
            confidence = 0.95  # Alta confiança para respostas de teste
            return answer, confidence

        if not self.client:
            error_msg = (
                "Cliente LLM não inicializado. Verifique as credenciais e dependências."
            )
            logger.error(error_msg)
            return error_msg, 0.0

        try:
            start_time = time.time()

            # Preparar o contexto com os documentos recuperados
            context = self._prepare_context(documents)

            # Construir o prompt para o LLM
            prompt = self._build_prompt(query, context)

            # Fazer a chamada ao LLM
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "Você é um assistente jurídico especializado, dedicado a fornecer informações precisas e relevantes sobre questões legais no Brasil. Use apenas as informações dos documentos fornecidos para responder às perguntas. Se a resposta não puder ser encontrada nos documentos fornecidos, admita que não tem informações suficientes. Sempre cite as fontes legais específicas usadas na sua resposta.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=self.temperature,
                max_tokens=1500,
            )

            # Extrair a resposta
            answer = response.choices[0].message.content

            # Calcular pontuação de confiança (simplificada)
            # Em um sistema mais complexo, isso poderia envolver análise das fontes citadas
            confidence = self._calculate_confidence(answer, documents)

            processing_time = time.time() - start_time
            logger.info(
                f"Resposta gerada em {processing_time:.2f}s com confiança {confidence:.2f}"
            )

            return answer, confidence

        except Exception as e:
            error_msg = f"Erro ao gerar resposta: {str(e)}"
            logger.error(error_msg)
            return f"Desculpe, ocorreu um erro ao processar sua consulta: {str(e)}", 0.0

    def _prepare_context(self, documents: List[Any]) -> str:
        """
        Prepara o contexto para o LLM com base nos documentos recuperados.

        Args:
            documents: Lista de documentos recuperados

        Returns:
            Texto de contexto formatado
        """
        if not documents:
            return "Nenhum documento relevante encontrado."

        context_parts = []

        for i, doc in enumerate(documents):
            # Extrai informações relevantes do documento
            content = (
                getattr(doc, "page_content", None)
                or getattr(doc, "content", None)
                or str(doc)
            )
            metadata = getattr(doc, "metadata", {})

            # Formata o documento para o contexto
            doc_info = f"--- Documento {i+1} ---\n"

            # Adiciona metadados relevantes
            if "source" in metadata:
                doc_info += f"Fonte: {metadata['source']}\n"
            if "title" in metadata:
                doc_info += f"Título: {metadata['title']}\n"
            if "date" in metadata:
                doc_info += f"Data: {metadata['date']}\n"

            # Adiciona o conteúdo do documento
            doc_info += f"Conteúdo:\n{content}\n\n"

            context_parts.append(doc_info)

        return "\n".join(context_parts)

    def _build_prompt(self, query: str, context: str) -> str:
        """
        Constrói o prompt para o LLM.

        Args:
            query: Consulta do usuário
            context: Contexto dos documentos

        Returns:
            Prompt formatado
        """
        prompt = f"""
Responda à seguinte consulta jurídica com base apenas nos documentos fornecidos:

CONSULTA:
{query}

DOCUMENTOS RELEVANTES:
{context}

INSTRUÇÕES:
1. Responda apenas com base nas informações dos documentos fornecidos.
2. Se a resposta não puder ser encontrada nos documentos, indique que não há informações suficientes.
3. Cite as fontes específicas (leis, artigos, jurisprudência) presentes nos documentos.
4. Forneça uma resposta clara e direta, em linguagem acessível.
5. Estruture sua resposta de forma lógica e organizada.
6. Mencione possíveis limitações ou exceções relevantes.

RESPOSTA:
"""
        return prompt

    def _calculate_confidence(self, answer: str, documents: List[Any]) -> float:
        """
        Calcula um score de confiança para a resposta.

        Args:
            answer: Resposta gerada
            documents: Documentos recuperados

        Returns:
            Score de confiança entre 0.0 e 1.0
        """
        # Implementação simplificada. Em um sistema real, usaríamos:
        # - Análise de citações de fontes específicas na resposta
        # - Relevância dos documentos recuperados (scores)
        # - Verificação de contradições entre documentos
        # - Modelo específico para avaliar confiança

        # Verificações básicas para ilustrar o conceito
        confidence = 0.5  # Base

        # Verifica se há fontes citadas na resposta
        if (
            "lei " in answer.lower()
            or "artigo " in answer.lower()
            or "jurisprudência" in answer.lower()
        ):
            confidence += 0.2

        # Verifica o número de documentos recuperados
        if len(documents) >= 3:
            confidence += 0.1
        elif len(documents) == 0:
            confidence -= 0.3

        # Verifica a existência de indicações de incerteza na resposta
        if (
            "não há informações suficientes" in answer.lower()
            or "não foi possível determinar" in answer.lower()
        ):
            confidence -= 0.2

        # Limita o score entre 0.0 e 1.0
        return max(0.0, min(1.0, confidence))

    def _generate_test_response(self, query: str, context: str) -> str:
        """
        Gera uma resposta simulada para fins de teste.

        Args:
            query: Consulta do usuário
            context: Contexto dos documentos

        Returns:
            Resposta simulada
        """
        # Verifica se o contexto contém Lei 8.112
        if "8.112" in context:
            return """
Com base nos documentos fornecidos, posso responder sua consulta sobre servidores públicos federais.

A Lei nº 8.112, de 11 de dezembro de 1990, estabelece o Regime Jurídico dos Servidores Públicos Civis da União, autarquias e fundações públicas federais.

De acordo com o Art. 5º da referida lei, os requisitos básicos para investidura em cargo público são:
- Nacionalidade brasileira
- Gozo dos direitos políticos
- Quitação com obrigações militares e eleitorais
- Nível de escolaridade exigido para o cargo
- Idade mínima de 18 anos
- Aptidão física e mental

É importante ressaltar que, conforme o § 2º do mesmo artigo, às pessoas portadoras de deficiência é assegurado o direito de se inscrever em concurso público, sendo reservadas até 20% das vagas oferecidas.

Fonte: Lei nº 8.112/1990, Art. 5º.
"""

        # Verifica se o contexto contém Constituição ou Art. 37
        elif "Constituição" in context or "Art. 37" in context:
            return """
Com base nos documentos fornecidos, posso esclarecer sua consulta sobre a administração pública.

O Art. 37 da Constituição Federal de 1988 estabelece que a administração pública direta e indireta de qualquer dos Poderes da União, Estados, Distrito Federal e Municípios deve obedecer aos seguintes princípios: legalidade, impessoalidade, moralidade, publicidade e eficiência.

Quanto ao ingresso no serviço público, a Constituição determina:
1. A investidura em cargo público depende de aprovação prévia em concurso público de provas ou provas e títulos (inciso II).
2. O prazo de validade do concurso é de até dois anos, prorrogável uma vez por igual período (inciso III).
3. Durante o prazo improrrogável do edital, o aprovado tem prioridade sobre novos concursados (inciso IV).

Fonte: Constituição Federal de 1988, Art. 37.
"""

        # Resposta genérica quando não encontra informações específicas
        else:
            return """
Após analisar os documentos fornecidos, não encontrei informações suficientes para responder à sua consulta de maneira precisa.

Os documentos disponíveis não abordam especificamente o tema da sua pergunta. Para fornecer uma orientação jurídica adequada sobre este assunto, seriam necessários documentos adicionais como legislação específica, jurisprudência ou doutrina relacionada.

Sugiro reformular sua consulta ou fornecer mais detalhes para que possamos localizar as informações pertinentes.
"""

    def health_check(self) -> str:
        """
        Verifica a saúde do componente.

        Returns:
            Status de saúde: "healthy" ou "unhealthy"
        """
        if self.client or self.api_key == "sk-test-key-development-only":
            try:
                if self.api_key == "sk-test-key-development-only":
                    return "healthy"

                # Tenta fazer uma chamada simples para verificar se o LLM está funcional
                self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[{"role": "user", "content": "teste"}],
                    max_tokens=5,
                )
                return "healthy"
            except Exception as e:
                logger.error(f"Erro no health check: {str(e)}")
                return "unhealthy"
        else:
            return "unhealthy"
