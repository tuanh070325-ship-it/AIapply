"""Check public employer source URLs. Reachability is NOT proof of an open vacancy."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
import argparse
import csv
import re
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
CAREER = re.compile(r'career|recruit|tuyen.?dung|tuyển.?dụng|join.us|cơ hội nghề', re.I)
BLOCKED = re.compile(r'just a moment|access denied|verify you are human|domain.{0,15}for sale', re.I)


def inspect(row):
    checked = datetime.now(timezone.utc).isoformat(timespec='seconds')
    result = dict(row, checked_at=checked, verification_status='unverified', http_status='',
                  resolved_url='', page_title='', hanoi_page_signal='false', discovered_career_links='',
                  scan_enabled='false', vacancy_status='not_verified', ranking_status='not_ranked')
    with httpx.Client(timeout=8, follow_redirects=True,
                      headers={'User-Agent': 'AIapply/1.0 (public career source verification)'}) as client:
        for attempt, url in enumerate(dict.fromkeys([row['career_url'], row['official_site']])):
            try:
                r = client.get(url)
                result['http_status'] = str(r.status_code)
                if r.status_code != 200:
                    result['verification_status'] = 'blocked_or_http_error'
                    continue
                soup = BeautifulSoup(r.text[:500000], 'lxml')
                title = soup.title.get_text(' ', strip=True) if soup.title else ''
                for tag in soup(['script', 'style']):
                    tag.decompose()
                text = soup.get_text(' ', strip=True)
                result.update(resolved_url=str(r.url), page_title=title[:180],
                              hanoi_page_signal=str(bool(re.search(r'Hà Nội|Ha Noi|Hanoi', text, re.I))).lower())
                if BLOCKED.search(title + ' ' + text[:500]):
                    result['verification_status'] = 'blocked_or_parked'
                    continue
                links = []
                for a in soup.find_all('a', href=True):
                    href = urljoin(str(r.url), a['href'])
                    label = a.get_text(' ', strip=True)
                    if CAREER.search(label) and href.startswith(('https://', 'http://')) and href not in links:
                        links.append(href)
                result['discovered_career_links'] = '|'.join(links[:8])
                if attempt == 0 and CAREER.search(str(r.url) + ' ' + title + ' ' + text[:1000]):
                    result['verification_status'] = 'career_page_reachable'
                    result['scan_enabled'] = 'true'
                    return result
                result['verification_status'] = 'corporate_page_only'
                return result
            except (httpx.HTTPError, ValueError):
                result['verification_status'] = 'network_or_parse_error'
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'campaign/companies_seed.tsv')
    parser.add_argument('--output', type=Path, default=ROOT/'campaign/companies.csv')
    parser.add_argument('--repair', action='store_true', help='Try career links discovered on the employer homepage')
    args = parser.parse_args()
    rows = list(csv.DictReader(args.input.open(), delimiter='\t'))
    existing = {}
    if args.repair and args.output.exists():
        existing = {r['company']: r for r in csv.DictReader(args.output.open())}
        pending = []
        for row in rows:
            old = existing.get(row['company'])
            if old and old['verification_status'] == 'career_page_reachable':
                continue
            if old:
                links = [u for u in old['discovered_career_links'].split('|')
                         if u.startswith('https://') and u.rstrip('/') != row['official_site'].rstrip('/')]
                if links:
                    row['career_url'] = links[0]
            pending.append(row)
    else:
        pending = rows
    out = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(inspect, row) for row in pending]
        for i, f in enumerate(as_completed(futures), 1):
            out.append(f.result())
            if i % 20 == 0:
                print(f'Checked {i}/{len(pending)} employer URLs', flush=True)
    priority = {r['company']: i for i, r in enumerate(rows)}
    refreshed = {r['company']: r for r in out}
    out = [refreshed.get(row['company']) or existing[row['company']] for row in rows]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(out[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(out)
    from collections import Counter
    print(dict(Counter(r['verification_status'] for r in out)))
    print('Saved', args.output)


if __name__ == '__main__':
    main()
