"""Curated evidence and small, rotating public-HTML scans. Never submits forms."""
from datetime import datetime, timezone
from pathlib import Path
import csv
import hashlib
import json
import logging
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import httpx
from agent.models import Job, JobSource
from agent.campaign_rules import folded, excluded_employer

log = logging.getLogger(__name__)


def curated(path: str) -> list[Job]:
    data = json.loads(Path(path).read_text())
    return [Job(id='curated_' + row['id'], source=JobSource.CUSTOM, company=row['company'],
                title=row['title'], location=row.get('location', ''), url=row['url'], apply_url=row['url'],
                description=row.get('description', ''), raw=row) for row in data['jobs']]


def watchlist(settings: dict, cfg: dict) -> list[Job]:
    rows = [r for r in csv.DictReader(Path(settings['path']).open()) if r.get('scan_enabled') == 'true']
    rows.sort(key=lambda r: int(r.get('priority', 3)))
    state_path = Path('.runtime/company_scan.json')
    state_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        state = json.loads(state_path.read_text())
    except (OSError, ValueError):
        state = {'cursor': 0, 'pages': {}}
    if not rows:
        return []
    offset = state.get('cursor', 0) % len(rows)
    count = min(int(settings.get('max_pages_per_run', 5)), len(rows))
    selected = [rows[(offset + i) % len(rows)] for i in range(count)]
    jobs = []
    with httpx.Client(timeout=12, follow_redirects=True) as client:
        for row in selected:
            url = row.get('resolved_url') or row['career_url']
            probe = Job(id='probe', source=JobSource.CUSTOM, company=row['company'], title='', url=url)
            if excluded_employer(probe, cfg):
                continue
            record = {'checked_at': datetime.now(timezone.utc).isoformat(), 'url': url, 'links': 0}
            try:
                response = client.get(url)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, 'lxml')
                seen = set()
                for anchor in soup.find_all('a', href=True):
                    title = anchor.get_text(' ', strip=True)
                    label = folded(title)
                    # Both internship and a technical title must be in the same link.
                    if not re.search(r'\bintern(?:ship)?\b|thuc tap|\btts\b', label):
                        continue
                    if not re.search(r'developer|software|ai engineer|lap trinh|full.?stack|front.?end|back.?end', label):
                        continue
                    link = urljoin(str(response.url), anchor['href']).split('#')[0]
                    if not link.startswith(('https://', 'http://')) or link.rstrip('/') == str(response.url).rstrip('/') or link in seen:
                        continue
                    seen.add(link)
                    identifier = hashlib.sha256(link.encode()).hexdigest()[:20]
                    jobs.append(Job(id='watch_' + identifier, source=JobSource.CUSTOM, company=row['company'],
                                    title=title[:240], url=link, apply_url=link, raw={
                                        'source_kind': 'employer', 'source_page': url, 'internship': True,
                                        'verified_on': datetime.now(timezone.utc).date().isoformat(),
                                        'vacancy_status': 'unknown', 'employment_type': 'unknown'}))
                    record['links'] += 1
                    if record['links'] >= int(settings.get('max_links_per_page', 12)):
                        break
                record['status'] = 'parsed_static_html'
            except httpx.HTTPError as exc:
                record['status'] = type(exc).__name__
                log.warning('Watchlist page unavailable: %s', row['company'])
            state['pages'][row['company']] = record
    state['cursor'] = (offset + count) % len(rows)
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2))
    return jobs


def refresh(job: Job) -> None:
    """Read the posting, using JobPosting structured data when available.

    No city inference from a corporate footer, no guess that a full-time job is part-time.
    """
    with httpx.Client(timeout=15, follow_redirects=True) as client:
        response = client.get(job.url)
        response.raise_for_status()
    soup = BeautifulSoup(response.text, 'lxml')
    for script in soup.find_all('script', type='application/ld+json'):
        try:
            data = json.loads(script.string or script.get_text())
        except ValueError:
            continue
        nodes = data if isinstance(data, list) else [data]
        nodes = [item for node in nodes if isinstance(node, dict) for item in node.get('@graph', [node])]
        for node in nodes:
            if not isinstance(node, dict) or node.get('@type') != 'JobPosting':
                continue
            if node.get('title'):
                job.title = node['title']
            locs = node.get('jobLocation', [])
            if isinstance(locs, dict):
                locs = [locs]
            names = []
            for loc in locs:
                address = loc.get('address', {}) if isinstance(loc, dict) else {}
                if isinstance(address, dict):
                    names.extend(str(address[k]) for k in ('addressLocality', 'addressRegion') if address.get(k))
            job.location = '; '.join(dict.fromkeys(names))
            employment = folded(str(node.get('employmentType', ''))).replace('-', '_')
            job.raw['employment_type'] = 'part_time' if 'part_time' in employment else 'full_time' if 'full_time' in employment else 'unknown'
            if node.get('validThrough'):
                job.raw['deadline'] = node['validThrough'][:10]
                job.raw['vacancy_status'] = 'listed'
            job.raw['source_kind'] = 'employer_jobposting'
            if node.get('description'):
                job.description = BeautifulSoup(node['description'], 'lxml').get_text('\n', strip=True)[:24000]
    if not job.description:
        main = soup.find('main') or soup.find('article') or soup
        for tag in main(['script', 'style', 'nav', 'footer']):
            tag.decompose()
        job.description = main.get_text('\n', strip=True)[:24000]
    job.raw['verified_on'] = datetime.now(timezone.utc).date().isoformat()
