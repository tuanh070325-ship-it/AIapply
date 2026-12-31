# Báo cáo sàng lọc ban đầu

**Mốc dữ liệu:** 31/12/2026. Sau khi push code ban đầu, đã chạy kiểm tra URL trên đủ 100 mục tiêu và quét tĩnh các trang careers truy cập được.

## Phạm vi watchlist

Watchlist có 100 nhà tuyển dụng mục tiêu. Sau khi thử lại bằng các link careers được website phát hiện, 69 trang careers truy cập được, 14 URL chỉ xác nhận trang doanh nghiệp, 11 lỗi mạng/parse và 6 trả lỗi HTTP hoặc bị chặn. Trong 69 trang careers, 62 trả HTML đủ để quét và 7 lỗi HTTP khi quét; bộ lọc tìm liên kết có nhãn internship cùng tiêu đề Dev/AI nhưng không thấy liên kết nào phù hợp. Một số trang dùng JavaScript hoặc board riêng, nên kết quả này không chứng minh rằng các công ty không có tin tuyển.

Trả lời được chỉ xác nhận trang careers truy cập được, không xác nhận doanh nghiệp có việc phù hợp, còn nhận hồ sơ, ở Hà Nội hay cho làm part-time. Danh sách không phải bảng xếp hạng chính thức. Chi tiết lần kiểm tra URL gần nhất nằm trong [`campaign/companies.csv`](../campaign/companies.csv).

## Các lead đã được sàng lọc

| Doanh nghiệp / vị trí | Kết quả | Cần chú ý |
| --- | --- | --- |
| [Weaverse – AI-first Software Engineer](https://weaverse.io/career) | Đủ điều kiện tạo bản nháp để review | Trang tuyển dụng nêu Intern/Fresher/Junior/Middle, part-time/full-time và Hà Nội. CV có nền tảng TypeScript, React/Next.js, Node.js và thương mại điện tử; Shopify Hydrogen là phần cần học thêm. Chưa gửi hồ sơ. |
| [Zinza – Thực tập sinh JavaScript](https://zinza.com.vn/jd/thuc-tap-sinh-javascript/) | Chờ xác nhận | Tin nêu part-time và tối thiểu 100 giờ/tháng. “Khoảng 5 buổi/tuần” chưa đủ để kết luận đáp ứng số giờ; cần xác nhận tin còn mở và lịch giờ của ứng viên. |
| [VinFast – Thực tập sinh Kỹ thuật](https://vinfast.com/vi/jobs/371) | Chờ xác nhận | Tin nêu nhiều địa điểm, trong đó có Hà Nội; thời lượng sáu tháng và điều kiện năm cuối/sinh viên mới tốt nghiệp. Chưa xác nhận có nhánh phần mềm ở Hà Nội, lịch part-time, hoặc điều kiện năm học. Chỉ theo dõi nếu vai trò đúng Dev/AI. |
| [VinFast – AI Collaborator](https://vinfast.com/vi/jobs/401?category=211&page=2) | Loại | Mốc tuyển đã qua theo thông tin đã thu thập; lịch ghi full-time. |
| [VinFast – Data Engineer](https://vinfast.zohorecruit.com/jobs/Careers/789504000035447055) | Loại | Trang tuyển dụng báo tin không còn khả dụng; không phải lead thực tập part-time đã xác nhận. |
| Protean, LTS, ELCOM, FiinGroup, FPT Retail | Loại các tin cũ trong dữ liệu | Các trang/listing đã ghi hạn tuyển qua hoặc thông báo dừng tuyển. Có thể theo dõi trang tuyển dụng mới; không tái sử dụng tin hết hạn. |
| JITS Innovation Labs – Backend/Frontend Intern | Chờ xác nhận | Có thông tin part-time và lịch nhiều buổi, nhưng listing đang là nguồn bên thứ ba; chưa xác minh tin còn mở trên kênh chính chủ. |
| A.N LAB – AI/Xử lý ảnh Intern | Loại | Trang tuyển dụng ghi đợt tuyển đã dừng. |
| Optimi AI – Chăm sóc khách hàng Intern | Loại | Không thuộc Dev/AI Engineer theo phạm vi ứng tuyển đã chốt. |

Các trường chi tiết, ngày kiểm chứng và nguồn nằm trong [`campaign/opportunities.json`](../campaign/opportunities.json). Dữ liệu tóm tắt từ nguồn tuyển dụng; hãy mở lại link trước khi ứng tuyển vì tin có thể đổi trạng thái.

## Nguyên tắc review

- Weaverse là lead duy nhất trong bộ dữ liệu ban đầu qua các điều kiện cứng để tạo bản nháp. Điều này không có nghĩa đã được model chấm điểm hoặc hồ sơ đã được nộp.
- Không suy ra số giờ từ số buổi, không coi trang career truy cập được là tin tuyển dụng đang mở, và không đoán địa điểm từ chân trang doanh nghiệp.
- VinFast tiếp tục nằm trong watchlist; chỉ đưa vào bản nháp nếu tin mới có bằng chứng về vị trí Dev/AI phù hợp, Hà Nội, part-time và điều kiện sinh viên.
- VNPT đã được ứng viên báo là đã nộp hồ sơ; Viettel bị loại theo yêu cầu. Không gửi lặp hay mở rộng ngoài phạm vi Dev/AI.
- Mọi CV và thư theo JD chỉ là bản nháp cần người dùng review. Luồng hiện tại không upload hoặc gửi hồ sơ.

Lần quét 100 URL và 69 trang careers ở trên chỉ là lần tìm link công khai đầu tiên; không gửi hồ sơ. Các lượt nền sau dùng batch nhỏ theo cấu hình để cập nhật watchlist. Với trang JavaScript/board riêng, cần kiểm tra thủ công hoặc bổ sung adapter trước khi coi là đã tìm hết tin tuyển.
