# Hướng dẫn cho Pháp: CV, hồ sơ, nguồn tuyển dụng và review

## 1. CV và hồ sơ đã điền

Mở `candidate/cv_dev.md`, `candidate/cv_ai.md`, `candidate/cv_weaverse.md` hoặc `candidate/cv_zinza_javascript.md` để sửa nội dung. Các PDF tương ứng nằm trong `output/pdf/`. Đã có số điện thoại, email, link portfolio và phần giới thiệu **Tham gia AI Thực chiến 2026, Bảng 7**.

CV công khai bỏ ngày sinh; bản gốc giữ tại `data/original_cv.pdf`. File chuẩn để agent đọc là `candidate/master_resume.md`. Khi cập nhật kinh nghiệm mới, sửa bản chuẩn và bổ sung bằng chứng trong `candidate/facts.yaml` trước; không chỉ thêm từ khóa vào CV theo JD.

Hồ sơ cục bộ ở `config.local.yaml`; mẫu công khai đã điền tại `config.yaml`. Đã đặt Hà Nội, part-time, khoảng 5 buổi/tuần, Dev/AI Intern. Các mục `availability_hours_per_week`, `availability_hours_per_month`, `earliest_start_date` đang để trống vì anh chưa chốt. Điền khi có thông tin chính xác; không cần đoán để chạy agent.

Dựng lại PDF sau khi sửa:

```sh
.venv/bin/python scripts/build_candidate_cvs.py
```

## 2. Thêm một link tuyển dụng cụ thể

Ví dụ cú pháp (thay URL và tên bằng tin thật):

```sh
.venv/bin/python main.py add-job 'https://doanh-nghiep.example/jobs/123' 'Tên doanh nghiệp' 'Backend Developer Intern'
```

Lệnh chỉ thêm URL vào `campaign/opportunities.json`, không gửi CV. Khi review, agent đọc JD và lấy dữ liệu JobPosting nếu trang hỗ trợ. Nếu không xác nhận được Hà Nội, part-time hoặc thực tập, tin sẽ ở trạng thái cần hỏi lại. Không điền `vacancy_status: listed` theo suy đoán.

Nếu anh tự đối chiếu được JD, bổ sung các trường có bằng chứng trong JSON: `location`, `employment_type` (`part_time`/`full_time`/`unknown`), `internship`, `deadline` (YYYY-MM-DD), `source_kind`, `verified_on`, `minimum_hours_per_month` nếu JD yêu cầu. Tin đã đóng giữ `expired` hoặc `closed`.

100 doanh nghiệp theo dõi nằm ở `campaign/companies.csv`; danh sách URL đầu vào ở `campaign/companies_seed.tsv`. Không phải cả 100 đang tuyển phù hợp. Để sửa một portal, thay URL trong TSV và chạy:

```sh
.venv/bin/python scripts/check_company_links.py
```

Các trang bị chặn/JavaScript cần mở kiểm tra bằng trình duyệt; không tìm cách vượt CAPTCHA. Scanner chỉ đọc tối đa 5 trang careers mỗi lượt, xoay vòng, không gửi hồ sơ.

## 3. Tạo báo cáo để review

Kiểm tra nhanh từ dữ liệu đã có, không dùng hạn mức model hoặc quét thêm doanh nghiệp:

```sh
.venv/bin/python main.py review --no-model --skip-company-scan
open reports/runs/latest.html
```

Cho OpenCode chấm độ phù hợp, chỉnh CV theo JD và viết thư nháp:

```sh
.venv/bin/python main.py review
open reports/runs/latest.html
```

Agent chỉ tạo CV cho tin qua các điều kiện cứng và giới hạn tối đa 3 tin/lượt. Báo cáo nêu rõ bản nào là CV đã chuẩn bị sẵn và bản nào do model tạo theo JD. Quota hoặc lỗi model không làm mất báo cáo; không chuyển sang model khác. `TAILORING_NOTES` không được đưa vào PDF.

Khi review, anh kiểm tra nguồn tuyển còn mở, lịch giờ phù hợp, nội dung CV đúng thực tế và những câu hỏi cần hỏi HR. Weaverse là lead phù hợp hiện tại theo nguồn chính chủ. Zinza cần xác nhận số giờ/tháng; các tin VinFast trong báo cáo còn điều kiện cần làm rõ hoặc đã đóng. Báo cáo chi tiết ban đầu ở `docs/INITIAL_REVIEW.md`.

**Không có đơn nào được gửi trong chế độ này.** `applications.mode: review_only`, `allow_submit: false`, `dry_run: true`; kể cả `submit-ready --auto` cũng bị chặn. VNPT/Viettel luôn bị loại theo cấu hình chiến dịch.

## 4. Đồng bộ và xem bản chạy nền

Sau khi sửa `.env`, hồ sơ, CV, code hoặc nguồn trong repo:

```sh
.venv/bin/python scripts/background.py install --interval 3600
```

Bản nền nằm ở `~/Library/Application Support/AIapply`, chạy mỗi giờ khi đăng nhập rồi thoát. Báo cáo nền: `~/Library/Application Support/AIapply/reports/runs/latest.html`. Mở bằng Finder hoặc:

```sh
open "$HOME/Library/Application Support/AIapply/reports/runs/latest.html"
```

Đừng chạy cùng lúc bản nguồn và bản nền như hai chiến dịch riêng. Muốn chạy thủ công cùng dữ liệu nền:

```sh
cd "$HOME/Library/Application Support/AIapply"
.venv/bin/python scripts/run_once.py
```

## 5. Dùng OpenCode hiểu đúng ngữ cảnh

Mở terminal tại repo và chạy OpenCode như thường lệ. `AGENTS.md` trỏ tới `docs/AI_CONTEXT.md` để AI đọc mục tiêu, nguồn sự thật và giới hạn. Có thể dùng lời nhắc:

> Đọc AGENTS.md, docs/AI_CONTEXT.md và candidate/facts.yaml. Tìm tin thực tập Dev/AI part-time ở Hà Nội phù hợp khoảng 5 buổi/tuần. Loại VNPT/Viettel. Kiểm tra VinFast nhưng không ép nhận việc trái chuyên môn. Chỉ chỉnh CV có nguồn và tạo báo cáo để tôi review; không gửi hoặc upload hồ sơ.

File `.env` chứa key chỉ ở máy, không copy vào prompt, ảnh chụp hoặc Git. Model runtime vẫn là OpenCode; không dùng Codex để chạy chiến dịch.
