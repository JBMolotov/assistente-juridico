import sys
import os
import unittest
from unittest.mock import patch, MagicMock

# Adiciona o diretório raiz ao path para importação de módulos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.llm.generator import ResponseGenerator


class TestResponseGenerator(unittest.TestCase):
    """
    Testes unitários para o gerador de respostas.
    """

    def setUp(self):
        """
        Configuração para os testes.
        """
        # Configura ambiente de teste
        os.environ["OPENAI_API_KEY"] = "test_key"
        os.environ["LLM_MODEL"] = "test_model"

        # Mock para o cliente OpenAI
        self.openai_mock = MagicMock()

    @patch("src.llm.generator.OpenAI")
    def test_init(self, mock_openai):
        """
        Testa a inicialização do gerador de respostas.
        """
        # Configura o mock
        mock_client = MagicMock()
        mock_openai.return_value = mock_client

        # Cria o gerador
        generator = ResponseGenerator(model_name="test-model")

        # Verifica se o cliente foi inicializado corretamente
        self.assertEqual(generator.model_name, "test-model")
        self.assertEqual(generator.api_key, "test_key")
        self.assertEqual(generator.client, mock_client)

    @patch("src.llm.generator.OpenAI")
    def test_generate(self, mock_openai):
        """
        Testa a geração de respostas.
        """
        # Configura o mock da API
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_choice = MagicMock()
        mock_message = MagicMock()

        mock_message.content = "Resposta de teste"
        mock_choice.message = mock_message
        mock_response.choices = [mock_choice]

        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client

        # Cria o gerador e documentos de teste
        generator = ResponseGenerator()

        # Mock de documentos
        mock_doc = MagicMock()
        mock_doc.page_content = "Conteúdo de teste"
        mock_doc.metadata = {"source": "Teste", "title": "Documento de Teste"}

        # Testa a geração de resposta
        query = "Pergunta de teste?"
        response, confidence = generator.generate(query, [mock_doc])

        # Verifica se a resposta foi gerada corretamente
        self.assertEqual(response, "Resposta de teste")
        self.assertGreaterEqual(confidence, 0.0)
        self.assertLessEqual(confidence, 1.0)

        # Verifica se a API foi chamada corretamente
        mock_client.chat.completions.create.assert_called_once()
        args, kwargs = mock_client.chat.completions.create.call_args
        self.assertEqual(kwargs["model"], generator.model_name)
        self.assertEqual(len(kwargs["messages"]), 2)

    def test_calculate_confidence(self):
        """
        Testa o cálculo de confiança.
        """
        generator = ResponseGenerator()

        # Resposta com alta confiança
        answer_high = (
            "De acordo com a Lei 8.112/90, artigo 10, o servidor público deve..."
        )
        confidence_high = generator._calculate_confidence(answer_high, [1, 2, 3])

        # Resposta com baixa confiança
        answer_low = "Não há informações suficientes para responder essa pergunta."
        confidence_low = generator._calculate_confidence(answer_low, [])

        # Verifica se a confiança foi calculada corretamente
        self.assertGreater(confidence_high, 0.6)  # Deve ser alta
        self.assertLess(confidence_low, 0.4)  # Deve ser baixa


if __name__ == "__main__":
    unittest.main()
