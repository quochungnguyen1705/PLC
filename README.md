PLC STUDIO — BẢN TÍCH HỢP CẢI TIẾN

Bản này hợp nhất các yêu cầu giao diện và giữ nguyên bộ mô phỏng Ladder/HMI, cấu hình I/O, build và upload.

GIAO DIỆN CÔNG NGHIỆP
- Thanh tiêu đề và thanh công cụ Ladder được tách thành hai dải để thao tác dễ nhận biết.
- Chuẩn hóa màu trạng thái, nút chính, vùng làm việc và kiểu chữ theo bảng màu công nghiệp.
- Danh mục phần tử Ladder có trạng thái chọn rõ ràng; tăng diện tích cửa sổ mặc định để phù hợp thanh công cụ mới.
- Thay đổi chỉ tập trung vào trình bày; các lệnh và callback chức năng hiện có được giữ nguyên.

SOẠN LADDER NHANH
- Bộ chọn lệnh Ladder nằm ngang phía trên vùng soạn thảo, chia nhóm Chọn/Tiếp điểm và Lệnh/Timer/Toán.
- Thao tác tăng/giảm hàng, cột và menu mạch mẫu nằm ngay trên ribbon.
- F1–F12 chọn nhanh NO, NC, COIL, WIRE, VWIRE, SELECT, EMPTY, SET, RESET, ALT, TON và CTU.
- Kéo qua ô trống để đặt liên tiếp tiếp điểm NO/NC hoặc khối cạnh lên/xuống.
- Phím mũi tên chuyển ô; Space đổi NO/NC; Enter sửa; Delete xóa; Ctrl+Shift+N chèn rung.
- Có mẫu Start/Stop tự giữ và Timer TON điều khiển ngõ ra.

MÔ PHỎNG
- Giữ các điều khiển vào số, thanh Analog, LED đầu ra, Watch/Force, mô phỏng Ladder và nút HMI.
- Cửa sổ mô phỏng rộng hơn, chia khu vực rõ ràng; nút Mô phỏng trên thanh chính vẫn hoạt động như trước.

SƠ ĐỒ ĐI DÂY
- Sơ đồ phối cảnh 3D giả lập, màu dây phân biệt Digital IN, Analog IN, Output và HMI/SPI.
- Tự lấy mapping từ cấu hình I/O và có thanh cuộn khi nhiều chân.
- Đây là sơ đồ tham khảo; kiểm tra pinout, điện áp và mass trước khi đấu nối.

HMI STUDIO
- Cửa sổ thiết kế rộng, preview TFT có khung, lưới xem trước và dấu chọn/kích thước widget.
- Mẫu Dashboard, Điều khiển bơm, Giám sát nhiệt độ; nhân bản trang/widget, căn giữa và menu chuột phải.
- Lưới chỉ hiển thị khi thiết kế, không đưa vào code chạy trên TFT.
- Mẫu dùng chữ ASCII vì font mặc định Adafruit GFX không hỗ trợ đầy đủ tiếng Việt.

HELP VÀ THƯ VIỆN
- Help có tìm kiếm lỗi thường gặp, nguyên nhân và cách khắc phục; mở từ menu hoặc Build Log.
- Quản lý thư viện Arduino: thêm từ thư mục hoặc ZIP, thay phiên bản sau xác nhận, xóa thư viện.
- Build tự truyền thư mục libraries cho Arduino CLI. Nếu thư mục cạnh ứng dụng không ghi được, dùng %LOCALAPPDATA%\PLC Studio\libraries.
- Arduino CLI và board core vẫn cần được cài riêng; thư viện TFT cần Adafruit GFX, Adafruit BusIO và driver phù hợp.

VS CODE
- Lệnh "Mở code sinh ra trong VS Code" lưu sketch .ino rồi mở bằng VS Code nếu đã cài.

Dùng logic.py để chạy ứng dụng Python hoặc lấy nội dung gói để đóng gói lại thành PLC_Studio.exe.
