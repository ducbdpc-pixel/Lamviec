# Kiểm tra router wifi

Chạy trên máy tính đang nối vào wifi cần kiểm tra. Cần Python 3.8+ (Windows: cài từ python.org, tick "Add to PATH").

## Chạy một lần

```
python kiemtra_router.py
```

Báo cáo gồm: độ trễ và mất gói tới router và ra Internet, tốc độ DNS, tốc độ tải, sóng/kênh wifi,
số mạng wifi hàng xóm trên từng kênh, danh sách mọi thiết bị đang kết nối, và gợi ý tăng tốc.
Mỗi lần chạy lưu một file trong thư mục `bao_cao/`.

## Xử lý thiết bị lạ

Lần chạy đầu, mọi thiết bị (trừ máy này và router) đều hiện là `[LẠ]`. Bạn xem từng cái:

```
python kiemtra_router.py --them a4:5e:60:01:02:03 "Điện thoại của mình"
python kiemtra_router.py --chan d2:11:22:33:44:55 "Không nhận ra"
python kiemtra_router.py --danh-sach
```

Mẹo nhận ra thiết bị: so MAC với mục Wi-Fi trong Cài đặt của từng điện thoại/laptop/TV.
Điện thoại đời mới dùng "địa chỉ riêng tư" (MAC ngẫu nhiên), mỗi mạng wifi một MAC khác.

`--chan` chỉ ghi lại; để chặn thật, vào trang quản trị router (thường `http://192.168.1.1`,
`192.168.0.1` hoặc in dưới đáy router), mục **MAC Filter / Access Control** thêm MAC đó vào danh sách chặn.
Sau đó **đổi mật khẩu wifi** (WPA2/WPA3, từ 12 ký tự) và **tắt WPS**, vì người lạ có thể đổi MAC để lách bộ lọc.

## Chạy định kỳ

**Windows** (mở Command Prompt trong thư mục này), chạy mỗi ngày lúc 8 giờ tối:

```
schtasks /create /tn "KiemTraRouter" /sc daily /st 20:00 /tr "python \"%CD%\kiemtra_router.py\" --khong-do-toc-do"
```

**macOS/Linux** (`crontab -e`), mỗi ngày 20:00:

```
0 20 * * * cd /duong/dan/router-check && python3 kiemtra_router.py --khong-do-toc-do
```

Script thoát với mã 2 khi có thiết bị lạ hoặc thiết bị cần chặn, để bạn gắn thêm thông báo nếu muốn.

## Tăng tốc định kỳ trong router (làm thủ công, vì mỗi hãng một giao diện)

- Hẹn giờ tự khởi động lại hàng tuần (nhiều router có mục *Reboot Schedule*), lúc 3-4 giờ sáng.
- Cập nhật firmware.
- Đổi DNS sang `1.1.1.1` và `8.8.8.8`.
- Dùng băng 5 GHz cho thiết bị gần router; đổi kênh 2.4 GHz theo gợi ý trong báo cáo.
- Bật QoS nếu có, ưu tiên máy làm việc/gọi video.
