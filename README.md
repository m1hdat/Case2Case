<div align="center">

<img src="screenshots/logo.png" alt="Logo Case2Case" width="620">

# Case2Case

**Game trinh thám 3D góc nhìn thứ nhất cho Android**

Vụ án đầu tiên: *Án mạng đêm Giáng sinh*

![Godot 4.8](https://img.shields.io/badge/Godot-4.8-478CBF?logo=godotengine&logoColor=white)
![GDScript](https://img.shields.io/badge/GDScript-521719)
![Android](https://img.shields.io/badge/Android-màn_hình_ngang-3DDC84?logo=android&logoColor=white)
![Ngôn ngữ](https://img.shields.io/badge/Ngôn_ngữ-Tiếng_Việt_%7C_English-CE9E50)

<img src="screenshots/title.jpg" alt="Màn hình chính: biệt thự Gorston Hall trong đêm" width="820">

</div>

## Giới thiệu

Nước Anh, thập niên 1930. Đêm 24 tháng 12, ông chủ biệt thự Gorston Hall bị giết trong căn phòng khoá trái, khi cả gia đình đang có mặt trong nhà. Bạn vào vai Hercule Poirot: khám hiện trường, thẩm vấn, tìm chỗ mâu thuẫn trong lời khai, rồi chỉ ra hung thủ trước mặt mọi người.

Cốt truyện dựa trên tiểu thuyết *Hercule Poirot's Christmas* (1938) của Agatha Christie. Đây là đồ án môn Mobile App Development.

## Hình ảnh trong game

| | |
|---|---|
| ![Sảnh chính](screenshots/hall.jpg) | ![Phòng ăn](screenshots/dining.jpg) |
| Sảnh chính | Phòng ăn |
| ![Sân hiên](screenshots/terrace.jpg) | ![Thẩm vấn](screenshots/questioning.jpg) |
| Sân hiên phía nam | Thẩm vấn |
| ![Buộc tội](screenshots/accuse.jpg) | ![Tạm dừng](screenshots/pause.jpg) |
| Khoanh người bạn nghi ngờ | Màn tạm dừng |

## Vụ án

| | Vụ | Tình trạng |
|---|---|---|
| 1 | Án mạng đêm Giáng sinh | Chơi được từ đầu đến cuối |
| 2 | Chưa công bố | Dự kiến |

## Có gì trong game

- **Biệt thự đi lại tự do:** hai tầng với gần 30 phòng và hành lang, sân hiên, khu vườn và hồ nước.
- **Khám nghiệm:** nhặt vật chứng lên, xoay và xem kỹ từng món.
- **Thẩm vấn:** hỏi từng người, dùng bằng chứng để bác lời khai. Đưa sai thì mất uy tín.
- **Sổ tay điều tra:** tự ghi manh mối, lời khai, nhân vật, giờ giấc và những câu hỏi còn bỏ ngỏ.
- **Vạch mặt hung thủ:** chọn một trong 12 người. Mỗi người phản ứng theo tính cách riêng và có người đứng ra bênh.
- **Năm chương**, có phim mở đầu và đoạn kết, tự lưu khi rời game.
- **Tiếng Việt và tiếng Anh**, đổi được ngay giữa ván.

## Chạy thử trên máy tính

Cần [Godot 4.8](https://godotengine.org/download) bản Standard (không phải bản .NET).

1. Clone repo này, hoặc chọn **Code → Download ZIP** rồi giải nén.
2. Mở Godot, chọn **Import** và trỏ tới tệp `project.godot`.
3. Chờ Godot nạp tài nguyên. Lần đầu có thể mất vài phút.
4. Nhấn **F5** để chơi.

### Điều khiển

| Hành động | Điện thoại | Máy tính |
|---|---|---|
| Đi lại | Cần điều khiển bên trái | `W` `A` `S` `D` hoặc phím mũi tên |
| Nhìn quanh | Vuốt nửa phải màn hình | Giữ và kéo chuột ở nửa phải màn hình |
| Xem, nói chuyện | Chạm vào vật hoặc người | Bấm chuột, hoặc `Enter` để chọn thứ ở giữa màn hình |
| Mở sổ tay | Nút sổ tay | `Tab` hoặc `N` |
| Tạm dừng | Nút quay lại | `Esc` |

### Xuất bản Android

1. Cài Android SDK, JDK 17 trở lên và bộ xuất (export templates) của Godot 4.8. Xem [hướng dẫn của Godot](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_android.html).
2. Trong Godot, mở **Project → Export**, chọn cấu hình **Android** có sẵn rồi xuất APK.

APK chạy trên Android 7.0 trở lên, máy 64-bit, nặng khoảng 250 MB.

> **Tình trạng:** đã chạy thử trên máy ảo Android 17, chưa đo hiệu năng trên điện thoại thật.

## Cấu trúc dự án

```text
src/
├── case/          Luật phá án, tiến độ và lưu game
├── data/          Nội dung vụ án dạng JSON, bản dịch tiếng Anh
├── flow/          Khám nghiệm, hội thoại, sổ tay, phim, màn vạch mặt hung thủ
├── levels/        Biệt thự và khu vườn
├── people/        Cách hiển thị nhân vật trong nhà
├── characters/    Mô hình và chân dung nhân vật
├── interaction/   Vật chứng và thao tác với đồ vật
├── player/        Di chuyển và góc nhìn
├── effects/       Lửa, ánh trăng, tự chỉnh độ nét theo máy
├── ui/            Giao diện
├── audio/         Nhạc và tiếng động
└── config/        Thông số điều khiển, âm thanh, tuỳ chọn
tests/             Kiểm thử tự động
screenshots/       Ảnh dùng trong README
CASE-01.md         Tài liệu thiết kế vụ án
```

Nội dung vụ án nằm trong `src/data/case_01/`, tách khỏi mã nguồn.

> ⚠️ `CASE-01.md` và `src/data/` tiết lộ hung thủ. Hãy chơi trước khi đọc.

## Kiểm thử

```sh
godot --headless --path . --import
godot --headless --path . -s res://tests/run.gd
```

Thay `godot` bằng đường dẫn tới tệp chạy Godot trên máy bạn. Thêm `-- unit/` để chỉ chạy một nhóm.

## Ghi công và bản quyền

- Nhân vật và cốt truyện gốc thuộc Agatha Christie Limited. Dự án chỉ phục vụ học tập, không phát hành thương mại và không liên kết với chủ sở hữu bản quyền. Lời thoại trong game được viết mới.
- Logo vẽ lại bằng nét vector theo một hình phác tạo bằng AI.
- Mô hình người dựng từ dữ liệu MakeHuman (CC0). Phông chữ dùng giấy phép SIL OFL 1.1.
- Dự án được phát triển với sự hỗ trợ của Claude Code và bộ [Claude Code Game Studios](https://github.com/Donchitos/Claude-Code-Game-Studios).

Danh sách đầy đủ ở [src/CREDITS.md](src/CREDITS.md).
