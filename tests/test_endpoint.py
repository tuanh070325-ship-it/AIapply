import os
import unittest
from unittest.mock import patch
import httpx
from agent import llm
from sources import custom_pages


class EndpointTests(unittest.TestCase):
    def request(self, handler, **env):
        client_type = httpx.Client
        transport = httpx.MockTransport(handler)
        with patch.dict(os.environ, {
            'LLM_PROVIDER': 'openai', 'LLM_BASE_URL': 'https://endpoint.test/v1/',
            'LLM_MODEL': 'private-model', 'LLM_CHEAP_MODEL': '', 'LLM_API_KEY': 'test-only',
            **env,
        }, clear=True):
            with patch.object(llm.httpx, 'Client', side_effect=lambda **kw: client_type(transport=transport, **kw)):
                return llm._api_chat.__wrapped__('system text', 'user text', 42,
                                                llm.cheap_model(), 'openai')

    def test_openai_endpoint_payload_and_auth(self):
        import json
        def handler(request):
            self.assertEqual(str(request.url), 'https://endpoint.test/v1/chat/completions')
            self.assertEqual(request.headers['authorization'], 'Bearer test-only')
            body = json.loads(request.content)
            self.assertEqual(body['model'], 'private-model')
            self.assertEqual(body['max_tokens'], 42)
            self.assertFalse(body['stream'])
            self.assertEqual(body['messages'][1]['content'], 'user text')
            return httpx.Response(200, json={'choices': [{'message': {'content': ' result '}}]})
        self.assertEqual(self.request(handler), 'result')

    def test_http_failure_not_treated_as_model_text(self):
        with self.assertRaises(httpx.HTTPStatusError):
            self.request(lambda r: httpx.Response(401))

    def test_empty_model_response_rejected(self):
        with self.assertRaises(ValueError):
            self.request(lambda r: httpx.Response(200, json={'choices': [{'message': {'content': ''}}]}))

    def test_model_is_required(self):
        with self.assertRaises(RuntimeError):
            self.request(lambda r: httpx.Response(200), LLM_MODEL='')

    def test_relative_job_links(self):
        self.assertEqual(custom_pages._absolute('https://company.test/careers/index.html', '../jobs/1'),
                         'https://company.test/jobs/1')
        self.assertEqual(custom_pages._absolute('https://company.test/careers', ''), '')

    def test_detail_text_excludes_scripts(self):
        class Client:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def get(self, url):
                return httpx.Response(200, request=httpx.Request('GET', url),
                                      text='<nav>menu</nav><main>Python engineer<script>tracking</script></main>')
        with patch.object(custom_pages.httpx, 'Client', return_value=Client()):
            self.assertEqual(custom_pages.fetch_description('https://company.test/jobs/1'), 'Python engineer')


if __name__ == '__main__':
    unittest.main()
