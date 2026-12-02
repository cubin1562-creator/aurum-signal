# AURUM Signal V3.0 — ứng dụng web PWA

Chỉ phân tích và ghi nhận tín hiệu, không MT5, không tài khoản sàn, không giao dịch thật hoặc giả lập. Mã mặc định OANDA:XAUUSD, nến M5 đóng; H1/H4 dùng nến khung lớn đã xác nhận. Quy tắc 5/8 đồng thuận, chênh lệch ít nhất 3 phiếu và H1/H4 cùng hướng; mức Entry/SL/TP là tham chiếu, chưa kiểm định lợi nhuận. Biểu đồ thị trường TradingView là widget độc lập, có thể trễ; biểu đồ tín hiệu chỉ chứa dữ liệu sau khi bắt đầu nhận webhook. App kiểm tra máy chủ mỗi 2 giây khi đang mở; không push nền; âm báo khi app đang mở sau khi bật. VPS chạy liên tục nhưng thị trường có giờ đóng cửa, dữ liệu có thể gián đoạn. Không dùng giá giả lập trên màn hình live. Demo riêng có nhãn rõ ràng.

## Chạy trên máy tính để kiểm thử
Cài Python 3.10 trở lên. Mở terminal trong thư mục aurum_app. Không cần thư viện Python ngoài chuẩn.

Linux/macOS:
```sh
export TV_WEBHOOK_TOKEN=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
python3 bot.py
```
Windows PowerShell:
```powershell
$env:TV_WEBHOOK_TOKEN = python -c "import secrets; print(secrets.token_hex(32))"
python bot.py
```
Mở http://localhost:8000. Mở http://localhost:8000/?demo=1 để xem dữ liệu minh họa. Local không nhận webhook Internet. Không dùng token demo cho production. Chạy `python -m unittest -v` để kiểm tra.

## Triển khai 24/7
1. Thuê VPS Linux, cài Docker Engine và Docker Compose plugin, cấu hình DNS A của tên miền trỏ tới IPv4 VPS. Mở TCP 80/443, bảo vệ SSH, không mở cổng 8000/8001 trực tiếp. Copy thư mục aurum_app lên VPS.
2. `cp .env.example .env`; tạo token ngẫu nhiên bằng `python3 -c 'import secrets; print(secrets.token_hex(32))'`. Token chỉ dùng cho webhook; không dùng mật khẩu TradingView hay mật khẩu sàn. Không chia sẻ URL webhook. Tạo hash đăng nhập dashboard: `docker run --rm -it caddy:2 caddy hash-password` và nhập mật khẩu mạnh khi được hỏi.
3. Điền DOMAIN, TV_WEBHOOK_TOKEN, DASHBOARD_USER, DASHBOARD_HASH trong `.env`, giữ dấu nháy đơn quanh bcrypt hash để tránh Compose nội suy ký tự $. Đặt quyền `chmod 600 .env`. Cấu hình mặc định Caddy lọc IP webhook TradingView; đối chiếu danh sách IP hiện tại ở tài liệu chính thức trước khi chạy. Nếu có reverse proxy/CDN phía trước, cần thiết lập xác thực nguồn phù hợp; không bỏ lọc IP một cách tùy tiện.
4. `docker compose up -d --build`; xem trạng thái `docker compose ps`, nhật ký `docker compose logs --tail=50 bot proxy`. Mở https://TEN-MIEN; đăng nhập bằng user/mật khẩu đã đặt. Dữ liệu SQLite lưu trong volume bot_data; sao lưu volume định kỳ. Khởi động lại container khi lỗi tiến trình theo restart policy; healthcheck chỉ báo lỗi, không tự chữa mọi lỗi. Đảm bảo Docker khởi động cùng VPS.
5. TradingView: bật 2FA, chọn đúng mã OANDA:XAUUSD, M5, nến thông thường. Mở Pine Editor, dán tradingview.pine, Save, Add to chart. Tạo Alert điều kiện chỉ báo Aurum Forex Bot — Any alert() function call. Trong Notifications bật Webhook URL và điền `https://TEN-MIEN/webhook/TOKEN_RIENG`. Cần gói TradingView hỗ trợ webhook và alert hoạt động; chú ý ngày hết hạn và kiểm tra log gửi. Chờ nến M5 đóng để nhận dữ liệu; không có lịch sử hồi tố. Đổi mã hoặc Pine Script thì tạo lại alert, đảm bảo BOT_SYMBOL tương ứng và dùng cơ sở dữ liệu mới để không trộn mã.
6. iPhone: Safari → địa chỉ HTTPS → đăng nhập → Chia sẻ → Thêm vào màn hình chính → Mở dưới dạng ứng dụng web (nếu có) → Thêm. Android: Chrome → menu → Cài đặt ứng dụng / Thêm vào màn hình chính (tùy trình duyệt). Đây không phải IPA/APK hay bản phát hành App Store. App cần Internet; khi mất kết nối hiện OFFLINE. VPS tiếp tục ghi tín hiệu khi điện thoại tắt, nhưng âm báo chỉ hoạt động khi app mở.

## Tài liệu chính thức
- https://www.tradingview.com/support/solutions/43000529348-how-to-configure-webhook-alerts/
- https://support.apple.com/en-ie/guide/iphone/iphea86e5236/ios

Chưa triển khai VPS, chưa kết nối TradingView thật, chưa kiểm thử Pine Editor, chưa thử cài trên iPhone vật lý, chưa backtest. Python và UI được kiểm tra cục bộ. Các chỉ báo chỉ là quy tắc đơn giản; điểm đồng thuận không phải xác suất thắng. Không đảm bảo lợi nhuận.
