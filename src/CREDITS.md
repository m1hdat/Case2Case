# Ghi công

Những thứ trong game không do nhóm tự làm, và giấy phép của chúng.

## Cốt truyện

Vụ án dựa trên tiểu thuyết *Hercule Poirot's Christmas* (1938) của Agatha Christie. Nhân vật và cốt truyện vẫn
còn bản quyền (Agatha Christie Limited). Game làm cho môn học; muốn phát hành ra ngoài thì phải xin phép trước.
Lời thoại trong game là viết mới, không chép từ sách.

## Con người (lưới 3D, chân dung)

Dựng từ dữ liệu của cộng đồng MakeHuman, giấy phép **CC0 1.0** (không bắt buộc ghi công).

| Thứ dùng | Tác giả | Lấy từ |
|---|---|---|
| Lưới người, dáng, khung xương | MakeHuman team | kho `makehumancommunity/makehuman` trên GitHub, phần dữ liệu |
| Da, mắt, lông mày, lông mi, răng, giày `shoes03` | MakeHuman team | gói `makehuman_system_assets` |
| Com lê: `toigo_male_suit_tie_and_jacket`, `toigo_male_suit_3`, `toigo_male_double-breasted_suit`, `toigo_suit_with_jacket_and_bowtie`, `toigo_female_suit` | MRT | gói `suits01` |
| Váy: `toigo_halter_dress_with_fluted_skirt`, `toigo_camisole_dress_with_full_skirt` | MRT | gói `dress01` |
| Áo choàng của Simeon: `mindfront_kimono` | Mindfront | gói `dress01` |
| Các nét mặt cơ bản | Mika Suominen | gói `faceunits01` |

Tóc, ria, vải, nét mặt từng người, tư thế và ảnh chân dung do các tập lệnh trong `characters/source/` làm ra.

Dữ liệu gốc không nằm trong repo. Muốn dựng lại thì tải các gói ở <https://static.makehumancommunity.org/assets/assetpacks.html>,
xếp vào một thư mục ngoài dự án: `mh/` (lưới gốc, `3dobjs`, `targets`, `rigs`) và `a/` (nội dung các gói), rồi:

```sh
python characters/source/make_people.py  <thư mục dữ liệu> portrait <thư mục ra> <người> <nét mặt> 600 750 40
python characters/source/make_figures.py <thư mục dữ liệu> <thư mục tạm> <thư mục ra> <người...>
```

Kiểm tra dòng `# license` trong từng tệp `.mhclo` trước khi thêm đồ mới: vài món của cộng đồng là AGPL3, không dùng được ở đây.

## Phông chữ

Giấy phép **SIL Open Font License 1.1**, toàn văn nằm cạnh phông trong `ui/fonts/`.

- Lora: The Lora Project Authors
- Playfair Display: The Playfair Display Project Authors
- Patrick Hand: Patrick Wagesreiter

## Âm nhạc và tiếng động

Tất cả do `audio/source/` tổng hợp, không dùng bản thu của ai: tiếng bước chân, cửa, đồ đổ, gió, gỗ cọt kẹt, cú kêu, vòi nhỏ giọt, chuông.

- Màn hình chính: *God Rest Ye Merry, Gentlemen* (dân ca Anh, thuộc về công chúng)
- Đoạn kết: *Silent Night* (Franz Xaver Gruber, 1818, thuộc về công chúng)
- Các bản còn lại (`story_theme`, `house_theme`, `inquiry_theme`, `finale_theme`, `dead_march`) viết riêng cho game này. Trong truyện David đàn khúc tang lễ của Handel. `dead_march` chỉ viết theo lối hành khúc thời đó, không phải bản nhạc của Handel.

## Bản tiếng Anh

Tự dịch từ lời tiếng Việt của game (`ui/en.po`, `data/en.po`), không chép từ nguyên tác.

## Ngôi nhà, khu vườn, giao diện, tranh, biểu tượng app

Do các tập lệnh trong `levels/source/`, `interaction/source/` và `ui/source/` làm ra, không dùng tài nguyên bên ngoài.
Riêng logo Case2Case: vẽ lại bằng nét vector (`ui/source/make_logo.py`) theo một hình phác tạo bằng AI.

## Công cụ

Godot Engine (MIT), Blender, NumPy, SciPy, Pillow, FFmpeg.
