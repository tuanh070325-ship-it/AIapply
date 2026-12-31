# AIapply

Agent Python tìm việc trên trang tuyển dụng doanh nghiệp, chỉnh CV theo JD và điền/gửi đơn bằng Playwright. Dùng endpoint AI riêng; không cần Codex, Claude Code hay model chạy trên máy.

Dựa trên [Dharma-aaryan/Job-Agent](https://github.com/Dharma-aaryan/Job-Agent), snapshot `628c203`. Tài liệu gốc: [docs/UPSTREAM_README.md](docs/UPSTREAM_README.md). Repo được nhập bằng lịch sử mới; giữ ghi nhận nguồn tại đây.

## Cài đặt

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
cp .env.example .env
cp config.yaml config.local.yaml
```

Nếu `.env` và `config.local.yaml` đã tồn tại, chỉnh trực tiếp, đừng ghi đè.

Điền `.env` cho endpoint OpenAI-compatible:

```dotenv
LLM_PROVIDER=openai
LLM_BASE_URL=https://YOUR-ENDPOINT/v1
LLM_MODEL=YOUR-MODEL
LLM_CHEAP_MODEL=
LLM_API_KEY=YOUR-KEY
LLM_TIMEOUT=120
```

`LLM_BASE_URL` là base URL, không bao gồm `/chat/completions`. Request dùng Chat Completions, `max_tokens`, `stream=false`. Model phụ để trống sẽ dùng cùng model chính. Endpoint có giao thức riêng cần adapter tương ứng. Với Anthropic SDK gốc, đặt `LLM_PROVIDER=anthropic` và các biến `ANTHROPIC_*`.

Điền hồ sơ thật, chức danh mục tiêu, danh sách board công ty và URL careers trong `config.local.yaml`. Đặt CV gốc tại `data/resume.pdf`. `.env`, cấu hình cục bộ, CV, dữ liệu học câu trả lời, DB và ảnh chụp đều không đưa lên Git.

## Chạy

```sh
.venv/bin/python main.py doctor
.venv/bin/python main.py discover --config config.local.yaml
.venv/bin/python main.py run --config config.local.yaml
.venv/bin/python main.py status
```

`doctor` kiểm tra biến cấu hình, chưa gọi API thật. Mặc định `dry_run: true`: điền form và chụp ảnh nhưng chưa gửi. Sau khi kiểm tra CV/form, đặt `applications.dry_run: false` để gửi tự động. `require_human_approval: false` phù hợp chế độ nền; câu hỏi không trả lời được vẫn cần xem lại. Không cần Apollo hoặc Google Sheets để chạy luồng chính.

## Chạy nền nhẹ máy trên macOS

```sh
.venv/bin/python scripts/background.py install --interval 3600
```

Dùng LaunchAgent, một lượt mỗi giờ, không có vòng lặp polling thường trực và không chạy chồng cùng job launchd. Chỉ cài khi đã có endpoint, hồ sơ và CV. Chạy lúc đăng nhập, không đánh thức máy đang ngủ. Mỗi lượt xử lý tuần tự tối đa 3 đơn, trình duyệt headless, API model ở endpoint bên ngoài. Chromium vẫn tiêu thụ tài nguyên trong thời gian điền form; chưa có benchmark CPU/RAM.

Log: `logs/background.out.log`, `logs/background.err.log`.

```sh
.venv/bin/python scripts/background.py remove
```

## Phạm vi hiện tại

- Đọc ATS Greenhouse/Lever/Ashby; custom careers dùng HTML tĩnh + LLM để trích link, tải chi tiết JD trước khi chấm điểm/chỉnh CV.
- Trang chỉ render bằng JavaScript, phân trang đặc thù, đăng nhập, CAPTCHA và form khác chuẩn có thể cần adapter hoặc người xử lý.
- PDF lỗi sẽ dừng job thay vì upload Markdown. Chỉnh CV vẫn cần kiểm tra vì chưa có bộ xác minh claim độc lập.
- Kết nối endpoint thật và nộp đơn thật chưa được kiểm chứng chỉ bằng unit test.

## Kiểm thử

```sh
.venv/bin/python -m unittest discover -s tests -v
```

Test dùng transport HTTP giả lập: request/auth/model endpoint, lỗi HTTP, response trống, thiếu model, URL tương đối và lấy văn bản JD. Không gửi đơn tuyển dụng trong test.
