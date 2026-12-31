import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from agent import llm, opencode_llm


def event(kind, **fields):
    return json.dumps({"type": kind, **fields})


class ResponseTests(unittest.TestCase):
    def test_returns_text_only_and_preserves_json(self):
        output = '\n'.join([
            'CLI notice', event('step_start'),
            event('reasoning', part={'text': 'private scratch text'}),
            event('text', part={'text': '{"score":'}),
            event('text', part={'text': '0.8}'}),
            event('step_finish', part={'reason': 'stop'}),
        ])
        self.assertEqual(opencode_llm.parse_response(output), '{"score":0.8}')

    def test_rejects_incomplete_or_truncated_results(self):
        for output in [event('text', part={'text': 'partial'}),
                       event('step_finish', part={'reason': 'stop'}),
                       event('step_finish', part={'reason': 'length'}),
                       event('tool_use', part={'tool': 'shell'})]:
            with self.subTest(output=output), self.assertRaises(opencode_llm.OpenCodeError):
                opencode_llm.parse_response(output)

    def test_quota_error_excludes_sensitive_response_body(self):
        output = event('error', error={'type': 'provider.free-limit', 'status': 429,
                                      'message': 'Free usage limit reached',
                                      'response': {'body': 'sensitive-debug-text'}})
        with self.assertRaises(opencode_llm.OpenCodeError) as caught:
            opencode_llm.parse_response(output)
        self.assertIn('Free usage limit', str(caught.exception))
        self.assertNotIn('sensitive-debug-text', str(caught.exception))

    def test_dispatch_uses_cli_once_without_http_fallback(self):
        with patch.dict(os.environ, {'LLM_PROVIDER': 'opencode',
                                   'LLM_MODEL': 'opencode/deepseek-v4.1-flash-free'}, clear=True):
            with patch.object(opencode_llm, 'chat', side_effect=opencode_llm.OpenCodeError('quota')) as native:
                with patch.object(llm, '_api_chat') as api:
                    with self.assertRaises(opencode_llm.OpenCodeError):
                        llm.chat('system', 'input')
                    native.assert_called_once()
                    api.assert_not_called()

    def test_rejects_other_provider_model(self):
        with self.assertRaises(opencode_llm.OpenCodeError):
            opencode_llm.model_id('openai/another-model')


class ProcessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.binary = self.root / 'fake-opencode'
        self.runtime = self.root / 'runtime'
        self.env = patch.dict(os.environ, {
            'OPENCODE_BIN': str(self.binary), 'LLM_TIMEOUT': '5', 'LLM_API_KEY': 'test-secret',
        }, clear=True)
        self.env.start()
        self.location = patch.object(opencode_llm, 'RUNTIME', self.runtime)
        self.location.start()

    def tearDown(self):
        self.location.stop()
        self.env.stop()
        self.temp.cleanup()

    def script(self, body):
        self.binary.write_text('#!' + sys.executable + '\n' + body)
        self.binary.chmod(0o700)

    def test_native_cli_contract(self):
        self.script('''import json, os, sys
args = sys.argv[1:]
assert args == ['run', '--standalone', '--format', 'json', '--archived', '--title', 'AIapply',
                '--agent', 'aiapply-text', '--model', 'opencode/test-free']
assert sys.stdin.read() == 'PRIVATE PROMPT'
assert os.environ['OPENCODE_API_KEY'] == 'test-secret'
assert os.environ['OPENCODE_CONFIG_PROJECT_DISABLE'] == '1'
cfg = json.loads(os.environ['OPENCODE_CONFIG_CONTENT'])
assert cfg['lsp'] is False and cfg['warming'] is False and cfg['snapshots'] is False
assert cfg['model'] == 'opencode/test-free'
agent = cfg['agents']['aiapply-text']
assert agent['request']['body']['max_tokens'] == 64
assert agent['system'].startswith('SYSTEM')
assert agent['permissions'] == [{'action':'*', 'resource':'*', 'effect':'deny'}]
print(json.dumps({'type':'text', 'part':{'text':'OK'}}))
print(json.dumps({'type':'step_finish', 'part':{'reason':'stop'}}))
''')
        self.assertEqual(opencode_llm.chat('SYSTEM', 'PRIVATE PROMPT', 64, 'opencode/test-free'), 'OK')

    def test_error_exit_reports_provider_message(self):
        self.script('''import json, sys
print(json.dumps({'type':'error', 'error':{'type':'provider.free-limit', 'message':'quota reached'}}))
sys.exit(1)
''')
        with self.assertRaisesRegex(opencode_llm.OpenCodeError, 'quota reached'):
            opencode_llm.chat('system', 'prompt', 64, 'opencode/test-free')

    def test_timeout_stops_private_process_group(self):
        self.script('''import subprocess, sys, time
from pathlib import Path
child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
Path('child.pid').write_text(str(child.pid))
time.sleep(60)
''')
        with patch.dict(os.environ, {'LLM_TIMEOUT': '0.5'}):
            with self.assertRaisesRegex(opencode_llm.OpenCodeError, 'without retry'):
                opencode_llm.chat('system', 'prompt', 64, 'opencode/test-free')
        child = (self.runtime / 'workspace/child.pid').read_text()
        state = subprocess.run(['/bin/ps', '-o', 'stat=', '-p', child], capture_output=True, text=True)
        self.assertTrue(not state.stdout.strip() or state.stdout.strip().startswith('Z'))


if __name__ == '__main__':
    unittest.main()
