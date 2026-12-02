# BOT TRADER AI VIP – V10 / Paper Trading

## Cập nhật app trên iPhone
1. Giải nén ZIP trong Tệp, mở thư mục bot_trader_v10.
2. Tải các file bên trong lên **gốc** repository hiện tại https://github.com/cubin1562-creator/aurum-signal/upload/main (không tải ZIP, không thêm thư mục bao ngoài). Commit changes. Dockerfile mới và paper.py bắt buộc.
3. Render > dịch vụ đang dùng > Manual Deploy > Deploy latest commit. Giữ DATA_SOURCE=twelvedata, TWELVEDATA_API_KEY, SINGLE_PORT=1, DASHBOARD_USER, DASHBOARD_PASSWORD (ít nhất 16 ký tự). Không đưa bí mật vào GitHub. Không cần MT5 hoặc tài khoản sàn. Có thể xóa các biến MT5_BRIDGE_TOKEN cũ và file mt5_bridge.py/account_readonly.py cũ khỏi repo; Dockerfile mới không dùng chúng và server không có endpoint MT5.
4. Mở lại URL cũ trong Safari, tải lại. /health phải báo version 10.0, mode PAPER_ONLY. Nếu WAIT DATA, kiểm tra Logs và quyền API cho mã đang chọn. Không có giá mới thì không tự mở lệnh.

## Tài khoản mô phỏng
- Một ví USD chung, 10.000 USD mỗi ngày theo múi giờ Việt Nam. Reset lúc server xử lý lần đầu sau 00:00; số dư ngày trước không chuyển sang ngày mới. Lệnh còn mở được định giá theo nến cuối đã quan sát, không giả định đã khớp tại 00:00. Báo cáo ngày liền trước lưu cùng ví.
- Mở BUY/SELL khi có plan hợp lệ từ nến M5 xác nhận, giá đóng nến là giá vào giả định. Không mở lại trên cùng nến; chỉ có một vị thế. Khi giữ vị thế, vòng quét ưu tiên mã đó kể cả người dùng chọn mã khác. Các mức TP 1R/2R/3R đóng 1/3 khối lượng lần lượt; SL đóng toàn bộ phần còn lại. Nếu một nến chạm SL lẫn TP, tính SL trước; khi giá mở vượt SL, dùng giá mở bất lợi. Nếu thiếu nến liên tục, thoát mô phỏng ở giá mở nến tiếp theo nhận được và đánh dấu GAP. Không giả lập đường giá đã mất.
- Rủi ro mục tiêu 0,5% số dư mỗi lệnh (bao gồm phí giả định); không đòn bẩy, khối lượng phân số và giá trị danh nghĩa tối đa theo số dư. Dừng mở lệnh khi số dư <= 9.800 USD; lỗ thực tế mô phỏng có thể vượt ngưỡng do gap. Phí giả định 0,01% giá trị danh nghĩa mỗi lượt mở/đóng; chưa mô hình hóa đầy đủ spread, slippage, swap, tick size hoặc phí thực của sàn.
- Lãi/lỗ thực hiện = số dư hiện tại trừ 10.000 USD (đã trừ phí giả định); floating theo giá đóng nến mới nhất, equity = số dư + floating, lãi/lỗ tổng ngày = equity - 10.000. Nếu giá quá cũ, equity/floating/tổng ngày để trống. Tỷ lệ thắng ảo = số vị thế đóng có P/L ròng dương / số vị thế đã đóng. Không tính phần trăm khi chưa có vị thế đóng. Nhật ký tối đa 100 sự kiện gần nhất trong ngày. Mức giá, khối lượng và kết quả chỉ là mô phỏng.
- Các mã USD quote, USD base và cổ phiếu/ETF USD trong catalog hỗ trợ P/L quy đổi đơn giản. Cặp chéo EUR/JPY và GBP/JPY vẫn xem chỉ báo nhưng chưa tự đặt lệnh mô phỏng vì thiếu tỷ giá quy đổi USD. Đồng HG1 và dầu dùng đơn vị giá giả định, không mô phỏng hợp đồng futures thật.
- Giữ bộ chỉ báo và bảng tỷ lệ thắng lịch sử V9 (TP1 trước SL trong 12 nến M5, tối thiểu 50 mẫu). Đây không phải xác suất thắng tương lai và khác tỷ lệ thắng của ví ảo. Không sinh số liệu giả trong chế độ thật. Robot chính, 4 nhện, 30 mã và dashboard V8/V9 được giữ.
- SQLite lưu ví trong cùng thư mục dữ liệu với bot. Render Free tự ngủ, có thể mất toàn bộ dữ liệu khi restart/redeploy. Muốn lưu bền cần persistent disk phù hợp và cấu hình BOT_DB trỏ vào đó; chưa triển khai hoặc mua dịch vụ thay người dùng. Không bảo đảm 24/24 với gói miễn phí. Một mã được quét mỗi lần; dữ liệu từng mã tùy quyền Twelve Data.

## Kiểm thử
`python -m unittest -q` — 42 bài, gồm kiểm tra TP chia phần, SELL, SL ưu tiên, duplicate, reset, gap, dữ liệu cũ, giới hạn danh nghĩa và lỗ ngày. Chưa xác nhận API thật, chưa kiểm thử trên iPhone vật lý hoặc giao dịch thực tế; chưa backtest hiệu quả chiến lược.
