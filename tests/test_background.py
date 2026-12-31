import fcntl
import os
from pathlib import Path
import tempfile
import unittest
import hashlib
from unittest.mock import patch

from scripts import background, run_once


class BackgroundTests(unittest.TestCase):
    def test_launchd_uses_one_shot_low_priority_worker(self):
        job = background.definition(3600)
        self.assertTrue(job['ProgramArguments'][1].endswith('/scripts/run_once.py'))
        self.assertEqual(job['StartInterval'], 3600)
        self.assertFalse(job.get('KeepAlive', False))
        self.assertFalse(job['RunAtLoad'])
        self.assertEqual(job['Nice'], 10)
        self.assertTrue(job['LowPriorityIO'])
        self.assertEqual(job['WorkingDirectory'], str(background.INSTALL))
        self.assertNotIn('/Documents/', job['ProgramArguments'][0])

    def test_deploy_copies_local_config_and_cv_without_overwriting_tracker(self):
        import yaml
        with tempfile.TemporaryDirectory() as tmp:
            source, target = Path(tmp) / 'source', Path(tmp) / 'installed'
            source.mkdir()
            for name in ('agent', 'apply', 'enrichment', 'notify', 'sources', 'storage', 'tailor', 'scripts', 'data'):
                (source / name).mkdir()
            for name in ('main.py', 'config.yaml', 'requirements.txt'):
                (source / name).write_text('')
            (source / '.env').write_text('LLM_API_KEY=test-only\n')
            (source / 'config.local.yaml').write_text('profile:\n  resume_path: data/cv.md\n')
            (source / 'data/cv.md').write_text('Verified CV')
            (target / '.venv/bin').mkdir(parents=True)
            (target / '.venv/bin/python').write_text('stub')
            (target / 'data').mkdir()
            (target / 'data/agent.db').write_text('existing tracker')
            (target / '.requirements.sha256').write_text(hashlib.sha256(b'').hexdigest())
            background.deploy(source, target)
            cfg = yaml.safe_load((target / 'config.local.yaml').read_text())
            self.assertEqual(cfg['profile']['resume_path'], 'data/master_resume.md')
            self.assertEqual((target / 'data/master_resume.md').read_text(), 'Verified CV')
            self.assertEqual((target / 'data/agent.db').read_text(), 'existing tracker')
            self.assertEqual((target / '.env').stat().st_mode & 0o777, 0o600)

    def test_waiting_worker_never_calls_model(self):
        previous = Path.cwd()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                config = root / 'config.local.yaml'
                config.write_text('profile: {}\nsources: {}\n')
                with patch.object(run_once, 'ROOT', root):
                    with patch('agent.llm.chat') as model:
                        self.assertEqual(run_once.main(config), 0)
                        model.assert_not_called()
        finally:
            os.chdir(previous)

    def test_existing_lock_skips_second_worker(self):
        previous = Path.cwd()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / '.runtime').mkdir()
                with (root / '.runtime/pipeline.lock').open('a+') as lock:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    with patch.object(run_once, 'ROOT', root):
                        self.assertEqual(run_once.main(root / 'unused.yaml'), 0)
        finally:
            os.chdir(previous)


if __name__ == '__main__':
    unittest.main()
