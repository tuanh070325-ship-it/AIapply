from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from agent import orchestrator
from agent.models import FitScore, Job, JobSource
from agent.opencode_llm import OpenCodeError
from storage import db


class QuotaResumeTests(unittest.TestCase):
    def test_quota_stops_batch_and_unscored_job_can_resume(self):
        cfg = {'profile': {'name': 'Test', 'email': 'test@example.invalid',
                           'desired_titles': ['Engineer'], 'resume_path': 'unused.pdf'},
               'filters': {'min_fit_score': 0.6}, 'enrichment': {'enabled': False}}
        first = Job(id='first', source=JobSource.CUSTOM, company='Test',
                    title='Engineer', url='https://example.invalid/first', description='Python engineer')
        second = first.model_copy(update={'id': 'second', 'url': 'https://example.invalid/second'})
        connect = db.conn
        with tempfile.TemporaryDirectory() as tmp:
            database = Path(tmp) / 'test.db'
            with patch.object(orchestrator, 'load_config', return_value=cfg), \
                 patch.object(orchestrator, 'discover_jobs', return_value=[first, second]), \
                 patch.object(orchestrator.resume_loader, 'load_resume', return_value='Verified facts'), \
                 patch.object(orchestrator.sheets, 'ensure_template'), \
                 patch.object(db, 'conn', side_effect=lambda: connect(database)), \
                 patch.object(orchestrator.fit_scorer, 'score', side_effect=OpenCodeError('quota')) as score:
                with self.assertRaises(OpenCodeError):
                    orchestrator.run()
                score.assert_called_once()
            with connect(database) as connection:
                self.assertEqual(connection.execute('SELECT COUNT(*) FROM jobs').fetchone()[0], 1)
                self.assertEqual(connection.execute('SELECT COUNT(*) FROM applications').fetchone()[0], 0)
            with patch.object(orchestrator, 'load_config', return_value=cfg), \
                 patch.object(orchestrator, 'discover_jobs', return_value=[first]), \
                 patch.object(orchestrator.resume_loader, 'load_resume', return_value='Verified facts'), \
                 patch.object(orchestrator.sheets, 'ensure_template'), \
                 patch.object(db, 'conn', side_effect=lambda: connect(database)), \
                 patch.object(orchestrator.fit_scorer, 'score', return_value=FitScore(score=0.2, reasoning='Low fit')) as score:
                orchestrator.run()
                score.assert_called_once()
            with connect(database) as connection:
                self.assertEqual(connection.execute('SELECT status FROM applications WHERE job_id=?', ('first',)).fetchone()[0], 'skipped')


if __name__ == '__main__':
    unittest.main()
