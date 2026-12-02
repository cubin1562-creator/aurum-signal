# AURUM Signal V4 — chỉ tín hiệu, không MT5

## Hai nguồn dữ liệu
- TradingView: biểu đồ nhúng miễn phí (độ trễ tùy nguồn); chế độ webhook cần tạo alert Pine Script và gói có quyền webhook, bật 2FA.
- Twelve Data: lấy OHLC XAU/USD M5/H1/H4, bot tự tính 8 nhóm chỉ báo. Cần API key của bạn và quyền XAU/USD, không đảm bảo gói miễn phí có đủ quyền. Đọc M5 mỗi 5 phút, H1/H4 khi đổi khung; khoảng 318 lượt/ngày khi chạy ổn định. Dữ liệu được xác nhận sau khi nến đóng, không phải tick. Chọn một chế độ, không trộn hai nguồn. Giá biểu đồ OANDA có thể khác Twelve Data. Không dùng dữ liệu cũ để phát tín hiệu.

## Chạy trên Render (khuyến nghị khi muốn có link iPhone)
1. Đăng ký https://twelvedata.com/ và tạo API key; kiểm tra quyền XAU/USD time_series 5min, 1h, 4h.
2. Giải nén, đưa **nội dung thư mục aurum_v4** lên repo GitHub riêng. Không đưa API key hay mật khẩu lên GitHub.
3. Tại https://dashboard.render.com/ tạo Blueprint từ repo đó; render.yaml cấu hình dịch vụ Python Starter trả phí và ổ đĩa lưu trữ. Xem chi phí trước khi xác nhận. Nhập TWELVEDATA_API_KEY trong Render; DASHBOARD_PASSWORD được tạo tự động, xem trong Environment. Nếu đổi nguồn, đổi cả BOT_DB sang một tệp khác để tránh trộn dữ liệu.
4. Mở URL HTTPS Render cấp. Đăng nhập Basic Auth với aurum và mật khẩu trên. Safari > Chia sẻ > Thêm vào màn hình chính. Khi thị trường mở, máy chủ đọc nến đã đóng; khi đóng hoặc lỗi API, app chờ và không coi dữ liệu cũ là tín hiệu mới.
5. Gói miễn phí Render có thể ngủ, không phù hợp chạy liên tục. Không chia sẻ công khai app/giá nếu gói dữ liệu không cho phép. Dịch vụ có thể gián đoạn; không đảm bảo uptime tuyệt đối.

## Chạy local (Python 3.10+)
macOS/Linux: `DATA_SOURCE=twelvedata TWELVEDATA_API_KEY='YOUR_KEY' python bot.py`
Windows PowerShell: `$env:DATA_SOURCE='twelvedata'; $env:TWELVEDATA_API_KEY='YOUR_KEY'; python bot.py`
Mở http://127.0.0.1:8000. Không cần TradingView alert ở chế độ này. Không công khai cổng local trực tiếp. Docker/Caddy dành cho VPS, cấu hình .env theo README cũ và đặt DATA_SOURCE/TWELVEDATA_API_KEY; dùng mật khẩu dashboard và HTTPS.

## Dùng webhook TradingView
Chọn DATA_SOURCE=tradingview, BOT_DB riêng, TV_WEBHOOK_TOKEN ngẫu nhiên >=32 ký tự, symbol OANDA:XAUUSD, khung 5 phút, thêm tradingview.pine vào Pine Editor, tạo alert Any alert() function call, URL https://ten-mien/webhook/TOKEN. Với Render SINGLE_PORT=1, webhook và dashboard dùng cùng cổng; webhook xác thực bằng token bí mật. Không công khai URL token. Xem README cũ cho VPS Caddy.

## Kiểm thử và giới hạn
`python -m unittest -v` kiểm tra dữ liệu mẫu; chưa kiểm thử API thật (thiếu key), chưa triển khai Render, chưa kiểm tra iPhone vật lý. AURUM_V4_Demo.html là xem trước giả lập, không kết nối máy chủ. Tín hiệu dựa quy tắc, chưa backtest; không phải tỷ lệ thắng và không đặt lệnh. Âm báo chỉ khi app mở. Không có tích hợp MT5 hoặc sàn.
