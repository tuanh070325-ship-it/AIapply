# AIapply

Agent Python tìm việc trên website tuyển dụng doanh nghiệp, chỉnh CV theo JD và điền/gửi đơn bằng Playwright. Model được gọi qua **OpenCode v2 CLI** với `opencode/deepseek-v4.1-flash-free`.

Dựa trên [Dharma-aaryan/Job-Agent](https://github.com/Dharma-aaryan/Job-Agent), snapshot `628c203`. Tài liệu gốc: [docs/UPSTREAM_README.md](docs/UPSTREAM_README.md).

## Luồng chạy

`launchd mỗi giờ → Python → crawl JD → OpenCode standalone → PDF → Playwright → SQLite`

Mỗi yêu cầu model chạy `opencode run --standalone --format json --archived`, truyền prompt qua stdin. Python đọc các sự kiện `text`; bỏ qua sự kiện reasoning và từ chối kết quả thiếu hoàn tất. OpenCode dùng agent chỉ tạo văn bản, công cụ bị chặn. Python điều khiển trình duyệt và lưu trạng thái.

Tiến trình OpenCode và private server được đóng sau mỗi yêu cầu; timeout sẽ dừng cả nhóm tiến trình. Không dùng Codex, không duy trì OpenCode server thường trực và không tự đổi model hay gọi API trực tiếp khi OpenCode lỗi. Phiên OpenCode được lưu cục bộ ở trạng thái archived; chia sẻ phiên bị tắt.

## Cài đặt

Cần Python và [OpenCode v2](https://opencode.ai/docs/cli/commands/) đã cài:

```sh
opencode --version
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
cp .env.example .env
cp config.yaml config.local.yaml
```

Nếu `.env` và `config.local.yaml` đã có, chỉnh trực tiếp, đừng ghi đè. Cấu hình model:

```dotenv
LLM_PROVIDER=opencode
LLM_MODEL=opencode/deepseek-v4.1-flash-free
LLM_CHEAP_MODEL=opencode/deepseek-v4.1-flash-free
LLM_API_KEY=YOUR-OPENCODE-KEY
LLM_TIMEOUT=180
OPENCODE_BIN=/absolute/path/to/opencode
```

Key được truyền cho OpenCode bằng biến môi trường `OPENCODE_API_KEY`, không xuất hiện trong đối số dòng lệnh. `OPENCODE_BIN` để trống sẽ tìm trong PATH hoặc `~/.opencode/bin/opencode`; đường dẫn tuyệt đối phù hợp launchd. `LLM_BASE_URL` không dùng trong chế độ `opencode`.

Điền hồ sơ thật, chức danh mục tiêu, board công ty hoặc URL careers trong `config.local.yaml`. Đặt CV gốc tại `data/resume.pdf`. `.env`, cấu hình cục bộ, CV, DB, ảnh chụp, thư mục runtime đều được Git bỏ qua.

## Kiểm tra và chạy

```sh
.venv/bin/python main.py doctor
.venv/bin/python main.py doctor --check-model
.venv/bin/python scripts/run_once.py
.venv/bin/python main.py status
```

`doctor` kiểm tra cấu hình và phiên bản CLI; `--check-model` gọi model thật. `run_once.py` kiểm tra hồ sơ/CV/nguồn việc trước, thiếu dữ liệu sẽ thoát mà không mở model hoặc trình duyệt. Có khóa để tránh hai worker chạy chồng.

Mặc định `dry_run: true`: điền form và chụp ảnh, chưa gửi đơn. Khi đã kiểm tra hồ sơ và form, đặt `applications.dry_run: false` để gửi tự động. `require_human_approval: false` cho phép chạy không tương tác; các câu hỏi chưa đủ thông tin vẫn có thể cần người xử lý.

Các lệnh pipeline trực tiếp vẫn có sẵn:

```sh
.venv/bin/python main.py discover --config config.local.yaml
.venv/bin/python main.py run --config config.local.yaml
```

Lệnh trực tiếp không dùng khóa của worker; dùng `scripts/run_once.py` khi chạy cùng lịch nền.

## Chạy nền trên macOS

```sh
.venv/bin/python scripts/background.py install --interval 3600
```

Lệnh cài đặt giữ repo ở Documents và triển khai code, `.env`, cấu hình và CV sang `~/Library/Application Support/AIapply`. Runtime có venv riêng; tracker và ảnh chụp đang có được giữ khi cài lại. Cách này cho phép LaunchAgent chạy mà không phải đọc thư mục Documents được macOS bảo vệ. Sau khi sửa `.env`, hồ sơ hoặc CV trong repo, chạy lại lệnh `install` để đồng bộ.

LaunchAgent `local.aiapply.agent` chạy một lượt mỗi giờ khi đăng nhập, ưu tiên CPU/I/O thấp. Giữa các lượt không giữ Python, Chromium hoặc OpenCode riêng của AIapply trong RAM. Khi thiếu CV/hồ sơ, mỗi lượt chỉ ghi trạng thái chờ rồi thoát. Không đánh thức máy đang ngủ.

Mỗi lượt xử lý tuần tự tối đa 3 đơn theo cấu hình mẫu; browser headless. Không tải model lên máy. Chromium và OpenCode vẫn dùng CPU/RAM khi đang làm việc; chưa đo benchmark cho lượt ứng tuyển hoàn chỉnh.

```sh
launchctl print gui/$(id -u)/local.aiapply.agent
.venv/bin/python scripts/background.py remove
```

Log nền nằm tại `~/Library/Application Support/AIapply/logs/background.out.log` và `background.err.log`. Gỡ LaunchAgent giữ lại runtime và dữ liệu cục bộ.

Xem trạng thái dữ liệu của bản chạy nền:

```sh
cd "$HOME/Library/Application Support/AIapply"
.venv/bin/python main.py status
```

Khi lịch nền đã cài, dùng worker ở thư mục runtime nếu muốn chạy thủ công; bản trong repo có tracker riêng.

## Hạn mức model free

OpenCode là client chính thức cho model free, nhưng hạn mức nhà cung cấp vẫn áp dụng. Nếu CLI trả `provider.free-limit` hoặc lỗi quota, lượt chạy dừng, giữ job chưa chấm điểm để thử lại ở lượt sau. Không tự retry cùng lời gọi và không chuyển sang model trả phí. Chạy qua OpenCode không khôi phục hạn mức đã hết. Xem [giới hạn truy cập model free](https://opencode.ai/docs/console/api/inference/#authentication).

## Phạm vi hiện tại

- Greenhouse/Lever/Ashby và careers HTML tĩnh; custom careers tải JD chi tiết trước khi chấm điểm/chỉnh CV.
- Trang render JavaScript, phân trang đặc thù, đăng nhập, CAPTCHA và form khác chuẩn có thể cần adapter hoặc người xử lý.
- PDF lỗi sẽ dừng job. Chỉnh CV vẫn cần kiểm tra vì chưa có bộ xác minh claim độc lập.
- Không cần Apollo hoặc Google Sheets để chạy luồng chính; tích hợp liên hệ tắt mặc định.
- Các adapter API `openai` và `anthropic` vẫn là lựa chọn thủ công; khi chọn `openai`, model ID phải theo endpoint đó, thường không có tiền tố `opencode/`.

## Kiểm thử

```sh
.venv/bin/python -m unittest discover -s tests -v
```

Bao gồm giao thức CLI/stdin/JSON, lỗi quota, kết quả thiếu/truncated, timeout và dừng tiến trình con, không fallback HTTP, worker chờ cấu hình, khóa chạy chồng, tiếp tục job sau lỗi model và adapter HTTP cũ. Test không nộp đơn thật.
