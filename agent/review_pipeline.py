"""Discover -> hard preference gates -> optional OpenCode drafts -> local report.

This module has no dependency on the application browser and never calls Submit.
"""
from datetime import date
from pathlib import Path
import hashlib
import json
import logging

from agent.campaign_rules import evaluate
from agent.models import Application, ApplicationStatus
from agent.opencode_llm import OpenCodeError
from sources import campaign
from storage import db, review_reports
from tailor import fit_scorer, resume_loader, resume_tailor, cover_letter

log = logging.getLogger(__name__)


def run(cfg: dict, no_model: bool = False, skip_company_scan: bool = False) -> Path:
    if cfg.get('applications', {}).get('mode') != 'review_only':
        raise ValueError('Review pipeline requires applications.mode=review_only')
    sources = cfg.get('sources', {})
    jobs = []
    if sources.get('curated', {}).get('enabled'):
        jobs.extend(campaign.curated(sources['curated']['path']))
    if sources.get('company_watchlist', {}).get('enabled') and not skip_company_scan:
        jobs.extend(campaign.watchlist(sources['company_watchlist'], cfg))
    # Prefer manually checked evidence when the scanner encounters the same URL.
    jobs = list({job.url: job for job in reversed(jobs)}.values())
    jobs.sort(key=lambda job: 0 if job.company == 'Weaverse' else 1)
    entries = []
    for job in jobs:
        if not job.description:
            try:
                campaign.refresh(job)
            except Exception as exc:
                job.raw['gaps'] = ['Không đọc được JD chi tiết: ' + type(exc).__name__]
        decision = evaluate(job, cfg)
        entries.append({'job': job.model_dump(mode='json'), 'status': decision.status,
                        'reasons': decision.reasons, 'gaps': decision.gaps})

    # Persist the full triage first, so a quota failure never loses the report.
    report = review_reports.write(cfg, entries)
    resume_text = resume_loader.load_resume(cfg['profile']['resume_path'])
    limit = int(cfg.get('applications', {}).get('max_per_run', 3))
    attempted = 0
    model_state = 'disabled_for_this_run' if no_model else 'not_called'
    cache_path = Path('.runtime/review_cache.json')
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        cache = json.loads(cache_path.read_text())
    except (OSError, ValueError):
        cache = {}
    with db.conn() as connection:
        for entry in entries:
            from agent.models import Job
            job = Job.model_validate(entry['job'])
            prior = connection.execute('SELECT status FROM applications WHERE job_id=?', (job.id,)).fetchone()
            if (prior and prior['status'] == ApplicationStatus.SUBMITTED.value) or job.raw.get('application_status') == 'submitted':
                entry.update(status='already_submitted', reasons=['Tracker ghi đã gửi; không tạo lại đơn'])
                continue
            db.upsert_job(connection, job)
            if entry['status'] != 'eligible':
                state = ApplicationStatus.SKIPPED if entry['status'] == 'rejected' else ApplicationStatus.NEEDS_HUMAN
                db.set_status(connection, Application(job=job, status=state, error='; '.join(entry['reasons'])))
                continue
            fingerprint = hashlib.sha256((resume_text + json.dumps(cfg['profile'], sort_keys=True, ensure_ascii=False)
                                          + json.dumps(entry['job'], sort_keys=True, ensure_ascii=False)).encode()).hexdigest()
            previous = cache.get(fingerprint)
            if previous and Path(previous['resume']).is_file():
                entry.update(previous)
                continue
            if no_model or attempted >= limit:
                entry['status'] = 'awaiting_model_draft'
                continue
            attempted += 1
            try:
                fit = fit_scorer.score(resume_text, cfg['profile'], job)
                entry['fit_score'] = fit.score
                entry['gaps'] += fit.gaps
                if fit.score < cfg.get('filters', {}).get('min_fit_score', 0.5):
                    entry['status'] = 'low_fit_review'
                    db.set_status(connection, Application(job=job, status=ApplicationStatus.NEEDS_HUMAN, fit=fit,
                                                         error='Điểm phù hợp dưới ngưỡng; không gửi'))
                    continue
                folder = Path('data/tailored')
                resume = resume_tailor.tailor(resume_text, cfg['profile'], job, folder)
                letter = cover_letter.write(resume_text, cfg['profile'], job, folder)
                from agent.models import TailoredApplication
                tailored = TailoredApplication(job_id=job.id, resume_path=str(resume), cover_letter_path=str(letter))
                db.set_status(connection, Application(job=job, status=ApplicationStatus.READY, fit=fit, tailored=tailored,
                                                     error='Review only; no application browser opened'))
                completed = {'status': 'draft_ready_for_review', 'resume': str(resume), 'cover_letter': str(letter),
                             'fit_score': fit.score, 'gaps': entry['gaps']}
                entry.update(completed)
                cache[fingerprint] = completed
                cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2))
                model_state = 'OpenCode draft generated; not submitted'
            except OpenCodeError as exc:
                entry.update(status='model_unavailable', reasons=entry['reasons'] + [str(exc)])
                model_state = str(exc)
                db.set_status(connection, Application(job=job, status=ApplicationStatus.FAILED, error=str(exc)))
                break
            except Exception as exc:
                entry.update(status='draft_error', reasons=entry['reasons'] + [type(exc).__name__ + ': ' + str(exc)])
                db.set_status(connection, Application(job=job, status=ApplicationStatus.FAILED, error=str(exc)))
            finally:
                report = review_reports.write(cfg, entries, model_state)
    return review_reports.write(cfg, entries, model_state)
