"""Hard preferences precede model scoring. Unknown evidence goes to review."""
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlparse

import yaml
from agent.models import Job


def folded(value: str) -> str:
    text = unicodedata.normalize('NFKD', value).casefold().replace('đ', 'd')
    return ''.join(c for c in text if not unicodedata.combining(c))


@dataclass
class Decision:
    status: str
    reasons: list[str] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)


def excluded_employer(job: Job, cfg: dict) -> str:
    company = folded(job.company)
    host = urlparse(job.url).hostname or ''
    names = cfg.get('filters', {}).get('exclude_companies', [])
    for name in names:
        if folded(name) in company:
            return name
    path = Path(cfg.get('filters', {}).get('exclusions_path', 'campaign/exclusions.yaml'))
    if path.is_file():
        for item in (yaml.safe_load(path.read_text()) or {}).get('employers', []):
            if any(folded(a) in company for a in item.get('aliases', [])):
                return item['name']
            if any(host == d or host.endswith('.' + d) for d in item.get('domains', [])):
                return item['name']
    return ''


def evaluate(job: Job, cfg: dict, today: date = None) -> Decision:
    today = today or date.today()
    raw = job.raw
    gaps = list(raw.get('gaps', []))
    blocked = excluded_employer(job, cfg)
    if blocked:
        return Decision('rejected', ['Doanh nghiệp bị loại: ' + blocked], gaps)
    title = folded(job.title)
    if raw.get('role_track') == 'non_technical' or re.search(
        r'\b(sales?|marketing|human resources|recruiter|business analyst|tester|data annotat|content|growth marketer)\b|'
        r'cham soc khach hang|kinh doanh|nhan su|tuyen sinh|gan nhan du lieu|ke toan|telesale', title
    ):
        return Decision('rejected', ['Không phải Dev/AI Engineer'], gaps)
    if re.search(r'\b(senior|staff|principal|lead|manager|director|head)\b', title):
        return Decision('rejected', ['Không phải cấp thực tập'], gaps)
    if raw.get('vacancy_status') in ('expired', 'closed'):
        return Decision('rejected', ['Tin đã hết hạn/dừng tuyển/không còn tồn tại'], gaps)
    deadline = raw.get('deadline')
    if deadline:
        try:
            if date.fromisoformat(deadline[:10]) < today:
                return Decision('rejected', ['Hạn nộp đã qua: ' + deadline], gaps)
        except ValueError:
            gaps.append('Cần xác nhận hạn nộp')

    holds = []
    technical = raw.get('role_track') in ('dev', 'ai') or bool(re.search(
        r'developer|software engineer|ai engineer|ai integration|machine learning|full.?stack|front.?end|back.?end|lap trinh', title))
    if not technical:
        return Decision('rejected', ['Chưa có bằng chứng là vị trí Dev/AI Engineer'], gaps)
    if not (raw.get('internship') is True or re.search(r'\bintern(?:ship)?\b|thuc tap|\btts\b', title)):
        holds.append('Chưa xác nhận nhận thực tập sinh')
    location = folded(job.location)
    if not location:
        holds.append('Chưa có địa điểm làm việc của chính vị trí này')
    elif not re.search(r'ha\s*noi|hanoi', location):
        return Decision('rejected', ['Địa điểm không phải Hà Nội: ' + job.location], gaps)
    elif any(place in location for place in ('hai phong', 'ho chi minh', 'da nang', 'bac ninh', 'hung yen')):
        holds.append('Tin có nhiều địa điểm; cần xác nhận đúng nhánh tại Hà Nội')
    schedule = raw.get('employment_type', 'unknown')
    if schedule == 'full_time':
        return Decision('rejected', ['Tin chỉ ghi full-time'], gaps)
    if schedule != 'part_time':
        holds.append('Chưa xác nhận part-time')
    profile = cfg.get('profile', {})
    for key, candidate_key, label in (
        ('minimum_hours_per_month', 'availability_hours_per_month', 'giờ/tháng'),
        ('minimum_hours_per_week', 'availability_hours_per_week', 'giờ/tuần'),
        ('minimum_sessions_per_week', 'availability_sessions_per_week', 'buổi/tuần'),
    ):
        required = raw.get(key)
        available = profile.get(candidate_key)
        if required and available is None:
            holds.append(f'Cần xác nhận đáp ứng {required} {label}; không suy ra từ số buổi')
        elif required and available < required:
            return Decision('rejected', [f'Lịch hiện có không đạt {required} {label}'], gaps)
    if raw.get('requires_final_year') and int(profile.get('graduation_year') or 9999) > today.year + 1:
        holds.append('JD yêu cầu năm cuối; ứng viên dự kiến tốt nghiệp 2028')
    if raw.get('source_kind') not in ('employer', 'employer_jobposting'):
        holds.append('Cần đối chiếu lại với nguồn chính chủ')
    if raw.get('vacancy_status') != 'listed':
        holds.append('Chưa xác nhận đợt tuyển hiện còn nhận hồ sơ')
    try:
        checked = date.fromisoformat(raw.get('verified_on', ''))
        if (today - checked).days > cfg.get('filters', {}).get('source_evidence_max_age_days', 7):
            holds.append('Nguồn cần kiểm tra lại vì quá thời hạn xác minh')
    except (ValueError, TypeError):
        holds.append('Thiếu ngày xác minh nguồn')
    return Decision('hold' if holds else 'eligible', holds or ['Đủ điều kiện để tạo bản nháp, chưa được phép gửi'], gaps)
