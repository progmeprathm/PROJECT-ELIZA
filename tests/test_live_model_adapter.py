import unittest
from unittest.mock import patch, MagicMock
from llms.adapters.cloud import CloudAPIAdapter
from llms.adapters.anthropic import AnthropicAdapter

class TestLiveModelAdapters(unittest.TestCase):

    @patch('llms.adapters.cloud.urllib.request.urlopen')
    def test_cloud_adapter_generate(self, mock_urlopen):
        # Mock successful JSON response
        mock_response = MagicMock()
        mock_response.read.return_value = b'{"choices": [{"message": {"content": "Hello!"}}]}'
        mock_urlopen.return_value.__enter__.return_value = mock_response

        adapter = CloudAPIAdapter(model_name="gpt-4o-mini", api_key="fake-key")
        result = adapter.generate("Say hello")
        
        self.assertEqual(result["output_text"], "Hello!")
        self.assertEqual(result["model"], "gpt-4o-mini")

    @patch('llms.adapters.anthropic.urllib.request.urlopen')
    @patch('llms.adapters.anthropic.get_api_key', return_value="fake-key")
    def test_anthropic_adapter_generate(self, mock_get_key, mock_urlopen):
        # Mock successful JSON response
        mock_response = MagicMock()
        mock_response.read.return_value = b'{"content": [{"text": "Hello Anthropic!"}]}'
        mock_urlopen.return_value.__enter__.return_value = mock_response

        adapter = AnthropicAdapter()
        result = adapter.generate("Say hello")
        
        self.assertEqual(result["output_text"], "Hello Anthropic!")
        self.assertEqual(result["model"], "claude-3-5-sonnet-20240620")

if __name__ == '__main__':
    unittest.main()
