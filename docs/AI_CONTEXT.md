# Ngữ cảnh bền vững cho OpenCode

## Mục tiêu hiện tại

Lê Văn Pháp muốn tìm và chuẩn bị hồ sơ thực tập part-time tại Hà Nội cho Dev và AI Engineer/AI Integration. Khả dụng khoảng 5 buổi/tuần. Chưa xác nhận mỗi buổi bao nhiêu giờ, số giờ/tháng, ngày bắt đầu và lịch sáng/chiều. Không tự coi 5 buổi là 5 ngày full-time.

Mục tiêu dài hạn là tiếp cận 100 doanh nghiệp phù hợp. Giai đoạn hiện tại **chỉ tạo CV theo JD và báo cáo để Pháp review**, chưa được tự nộp hoặc gửi thông tin đến nhà tuyển dụng. Không lấy số lượng thay chất lượng hoặc báo nhầm “100 đơn đã gửi”.

## Nguồn hồ sơ

1. `candidate/facts.yaml`: sổ dữ kiện và giới hạn những gì có thể khẳng định.
2. `candidate/master_resume.md`: CV gốc được biên tập thành văn bản sạch từ PDF ứng viên cung cấp.
3. Portfolio: https://phaple-dev.github.io/ và bản tiếng Việt https://phaple-dev.github.io/ho-so.html.
4. PDF gốc được giữ riêng tại `data/original_cv.pdf`, không đưa lên repo vì có ngày sinh. CV công khai có email và điện thoại 0328673102 theo sự đồng ý của ứng viên.

Hồ sơ chính: sinh viên Khoa học máy tính, Đại học Thăng Long, 2024-2028 dự kiến. ARCANIC (06/2025-08/2026), 3BOW Digital (12/2025-02/2026), Chạm Vân (09/2025-11/2025) và Telegram Ads AI Bot (03/2026-06/2026). Các khoảng thời gian có chồng nhau; không cộng dồn thành số năm kinh nghiệm.

Kỹ năng có nguồn: Next.js, TypeScript, Tailwind CSS, Node.js, NestJS, REST APIs, MySQL, Docker, Linux, Nginx, Git, AI APIs, tích hợp RAG/chatbot, n8n, OpenClaw; đọc hiểu tài liệu kỹ thuật tiếng Anh. Trọng tâm phù hợp nhất là web/backend và AI ứng dụng, không tự biến thành chuyên gia nghiên cứu hoặc huấn luyện model.

Phần giới thiệu hoạt động: **“Tham gia AI Thực chiến 2026, Bảng 7”** và liên kết portfolio. Không thêm đoạn giải thích về việc chưa đạt giải vào CV. Ứng viên yêu cầu **bỏ VNPT AI/VPNT AI**. Không tự thêm giải thưởng, thứ hạng hay chứng chỉ.

## Phạm vi tuyển dụng

- Chỉ Dev/AI Engineer/AI Integration ở cấp thực tập. Không sale, marketing, chăm sóc khách hàng, gán nhãn dữ liệu, Business Analyst, Tester hoặc công việc ngoài chuyên ngành chỉ vì tên doanh nghiệp có chữ AI.
- Hà Nội và part-time phải là điều kiện của chính vị trí. Địa chỉ trụ sở ở footer không chứng minh vị trí ở Hà Nội.
- Tin hết hạn/dừng tuyển bị loại. Lịch chưa rõ, chỉ có nguồn thứ ba, thiếu địa điểm hoặc yêu cầu giờ làm chưa xác nhận được giữ ở trạng thái cần review.
- VNPT: đã ứng tuyển theo lời ứng viên, chưa biết vị trí/ngày/kết quả; chặn gửi lại toàn nhóm. Viettel: loại theo yêu cầu. Xem `campaign/exclusions.yaml`.
- Ưu tiên tìm cơ hội VinFast. Tin kỹ thuật chung có cả Hải Phòng hoặc yêu cầu năm cuối không tự được xem là phù hợp. Chỉ chọn nhánh phần mềm/AI; không chuyển sang cơ khí, điện, bán xe hoặc vận hành ngoài chuyên ngành.

## Dữ liệu và điều cần hiểu đúng

`campaign/companies.csv` gồm 100 doanh nghiệp/đơn vị tuyển dụng để theo dõi, ưu tiên các hãng công nghệ và doanh nghiệp lớn có nhu cầu kỹ thuật tại Việt Nam. Không phải bảng xếp hạng Top 100 đã được một tổ chức chứng nhận. Một số đơn vị cùng tập đoàn được ghi rõ ở cột `group`. Không có bằng chứng rằng cả 100 đang nhận thực tập part-time tại Hà Nội.

`verification_status=career_page_reachable` chỉ nghĩa là lần kiểm tra đọc được trang nguồn; không chứng minh đang có vacancy phù hợp. Những trang chỉ có corporate homepage, bị chặn hoặc lỗi mạng không tự được đổi thành nguồn đã xác minh. `hanoi_page_signal` cũng không thay cho địa điểm JD.

`campaign/opportunities.json` là lead đã đọc và tóm tắt có nguồn/ngày kiểm tra. Giữ nguyên trạng thái hết hạn của các tin VinFast, Protean, LTS, ELCOM, FiinGroup hoặc FPT Retail đã đóng; chỉ thay khi có nguồn mới. Không dùng một tin cũ hoặc trang tổng hợp làm bằng chứng vị trí hiện còn mở.

## Runtime và giới hạn

Python điều phối, OpenCode v2 CLI tạo văn bản, Playwright chỉ được dùng khi chức năng ứng tuyển được yêu cầu riêng trong tương lai. Trong chiến dịch hiện tại, review pipeline không mở form hoặc upload tài liệu.

Model: `opencode/deepseek-v4.1-flash-free`. Mỗi call là một private standalone process, không dùng Codex, không giữ OpenCode server thường trực, không tự chuyển model trả phí. Quota free vẫn áp dụng. Khi lỗi model, giữ báo cáo và dừng lời gọi model trong lượt đó; không giả vờ CV mẫu là output của model.

Bản repo ở Documents; bản lịch nền ở `~/Library/Application Support/AIapply` để macOS launchd không phải đọc Documents. Sau khi sửa hồ sơ, nguồn, `.env` hoặc code trong repo, chạy lại `scripts/background.py install` để đồng bộ. Dữ liệu tracker của runtime được giữ.

## Quy trình làm việc cho OpenCode

1. Đọc AGENTS và tài liệu này; kiểm tra thay đổi cục bộ và các dữ kiện nguồn.
2. Kiểm tra JD còn mở, đúng Dev/AI, Hà Nội, thực tập và part-time. Ghi URL, ngày kiểm tra và các điều chưa rõ.
3. Viết CV riêng từ dữ kiện có nguồn; chỉ đổi cách diễn đạt/thứ tự để khớp JD. Không thêm kỹ năng của JD vào CV nếu ứng viên chưa có.
4. Xuất PDF, kiểm tra bố cục và văn bản; báo cáo lý do phù hợp, khoảng trống, điều cần hỏi, link JD và CV.
5. Dừng ở review. Chỉ khi Pháp yêu cầu cụ thể một bước gửi đơn mới được bàn việc thay đổi trạng thái; không tự mở khóa cơ chế gửi hiện tại.

Lệnh xem hướng dẫn: đọc `docs/USER_GUIDE.md`. Lệnh tạo báo cáo không gọi model: `.venv/bin/python main.py review --no-model --skip-company-scan`. Lệnh review có OpenCode: `.venv/bin/python main.py review`.
