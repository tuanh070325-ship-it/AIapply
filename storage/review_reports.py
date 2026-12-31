"""Local review artifacts; no notifications, uploads, or recruiter contact."""
from collections import Counter
from datetime import datetime, timezone
import csv
import html
import json
import os
from pathlib import Path

import markdown


def _cell(text) -> str:
    return html.escape(str(text)).replace('|', '/').replace('\n', ' ')


def write(cfg: dict, entries: list[dict], model_state: str = 'not_called') -> Path:
    path = Path(cfg.get('campaign', {}).get('report_path', 'reports/runs/latest.md'))
    path.parent.mkdir(parents=True, exist_ok=True)
    company_path = Path(cfg.get('campaign', {}).get('companies_file', 'campaign/companies.csv'))
    companies = list(csv.DictReader(company_path.open())) if company_path.exists() else []
    count = Counter(row.get('verification_status') for row in companies)
    statuses = Counter(item['status'] for item in entries)
    lines = ['# Báo cáo review - Lê Văn Pháp', '',
             'Cập nhật: ' + datetime.now(timezone.utc).isoformat(timespec='seconds'), '',
             '**Chế độ chỉ tạo bản nháp và báo cáo. Chưa gửi đơn, upload CV hoặc liên hệ nhà tuyển dụng.**', '',
             '- Mục tiêu: Dev/AI Engineer Intern, Hà Nội, part-time khoảng 5 buổi/tuần.',
             '- VNPT đã ứng tuyển; Viettel loại theo yêu cầu. Không ghi thêm VNPT AI trong CV.',
             f'- Watchlist: {len(companies)} doanh nghiệp/đơn vị tuyển dụng; đây không phải bảng xếp hạng Top 100 chính thức.',
             f'- URL careers đọc được: {count["career_page_reachable"]}; trạng thái này không chứng minh có việc part-time đang mở.',
             '- Các nguồn chỉ có trang doanh nghiệp, lỗi mạng hoặc bị chặn cần xác minh thủ công.',
             '- Model: ' + _cell(model_state),
             '- Kết quả: ' + ', '.join(f'{k}: {v}' for k, v in sorted(statuses.items())), '',
             '## Các vị trí đã đối chiếu', '',
             '| Doanh nghiệp / vị trí | Kết quả | Điều kiện / điểm cần review | CV |',
             '|---|---|---|---|']
    for entry in entries:
        job = entry['job']
        notes = entry.get('reasons', []) + entry.get('gaps', [])
        cv = entry.get('resume') or job.get('raw', {}).get('reference_cv')
        cv_link = ''
        if cv and Path(cv).is_file():
            relative = os.path.relpath(Path(cv).resolve(), path.parent.resolve()).replace(' ', '%20')
            cv_link = f'[Mở CV]({relative})'
            if not entry.get('resume'):
                cv_link += ' (bản chuẩn bị từ nguồn hồ sơ, chưa phải output model)'
        lines.append('| [' + _cell(job['company'] + ' - ' + job['title']) + '](' + job['url'].replace(' ', '%20') + ') | ' +
                     _cell(entry['status']) + ' | ' + _cell('; '.join(notes)) + ' | ' + cv_link + ' |')
    lines += ['', '## Cách review', '',
              '1. Mở JD chính chủ, kiểm tra còn tuyển và đúng địa điểm/lịch thực tập.',
              '2. So CV với candidate/facts.yaml; kiểm tra ngày làm việc, kỹ năng, hoạt động AI và thông tin liên hệ.',
              '3. Phản hồi sửa CV hoặc chọn vị trí muốn ứng tuyển. Báo cáo này không phải lệnh gửi đơn.', '',
              '## Phạm vi kiểm tra', '',
              'Nguồn tuyển dụng có thể hết hạn hoặc thay đổi sau thời điểm kiểm tra. Tin chỉ có nguồn thứ ba, '
              'không rõ part-time, thiếu địa điểm hoặc chưa rõ số giờ được giữ lại để hỏi, không coi là đủ điều kiện.',
              'Mục tiêu 100 là phạm vi theo dõi doanh nghiệp; không phải 100 đơn đã gửi hoặc 100 chỗ thực tập đang mở.']
    text = '\n'.join(lines) + '\n'
    path.write_text(text)
    path.with_suffix('.json').write_text(json.dumps({'model_state': model_state, 'entries': entries}, ensure_ascii=False, indent=2))
    body = markdown.markdown(text, extensions=['tables'])
    path.with_suffix('.html').write_text('<!doctype html><html lang="vi"><meta charset="utf-8">'
                                      '<title>AIapply - Review</title><style>body{font:16px/1.6 system-ui;max-width:1200px;margin:32px auto;padding:0 20px}'
                                      'table{border-collapse:collapse;width:100%}td,th{border:1px solid #ddd;padding:10px;text-align:left}'
                                      'a{color:#075ea8}th{background:#f2f5f9}</style>' + body + '</html>')
    return path
