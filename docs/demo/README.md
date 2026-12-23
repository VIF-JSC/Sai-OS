# Sai OS 1.0.0 — Ảnh chụp demo

Toàn bộ ảnh được chụp từ máy ảo QEMU/KVM (UEFI, 4 vCPU, 6 GB RAM, ổ 40 GB, màn hình 1920×1080)
chạy ISO `Sai-1.0.0-amd64.iso` build từ repo này (`sudo ./saibuild`, ngày 18/10/2026).
Ảnh live session dùng user `mint`; ảnh sau cài đặt dùng tài khoản demo `sai` / máy `sai-demo`.

## 1. Khởi động

| | |
|---|---|
| ![](01-khoi-dong/01-grub-iso.png) Menu GRUB của ISO (có mục *Install Sai*) | ![](01-khoi-dong/02-boot-splash.png) Boot splash Plymouth (theme Sai) |
| ![](01-khoi-dong/04-man-dang-nhap.png) Màn đăng nhập (slick-greeter) | ![](01-khoi-dong/05-man-khoa.png) Màn khóa (tự khóa sau 5 phút) |

## 2. Giao diện

| | |
|---|---|
| ![](02-giao-dien/01-desktop-live.png) Desktop live session | ![](02-giao-dien/02-desktop-da-cai.png) Desktop sau khi cài |
| ![](02-giao-dien/03-trang-chao-mung.png) Trang *Welcome to Sai* (tự mở lần đăng nhập đầu) | ![](02-giao-dien/04-system-settings.png) System Settings |
| ![](02-giao-dien/05-terminal-fastfetch.png) Terminal + `fastfetch` với logo Sai | |

## 3. Menu Start (Cinnamenu)

| | | |
|---|---|---|
| ![](03-menu/01-start-menu.png) Tất cả ứng dụng | ![](03-menu/02-menu-office.png) Nhóm Office (WPS) | ![](03-menu/03-menu-administration.png) Nhóm Administration |

## 4. Hình nền

| | |
|---|---|
| ![](04-hinh-nen/02-wallpaper-mac-dinh.png) Hình nền mặc định (`/usr/share/backgrounds/sai/default.png`) | ![](04-hinh-nen/01-backgrounds-settings.png) Settings → Backgrounds |
| ![](04-hinh-nen/03-wallpaper-sai-dark-4k.png) `sai-dark.png` (4K) | ![](04-hinh-nen/04-wallpaper-sai-light-4k.png) `sai-light.png` (4K) |

## 5. Cấu trúc thư mục

| | |
|---|---|
| ![](05-cau-truc-thu-muc/02-home-da-cai.png) Thư mục Home (`/home/sai`) | ![](05-cau-truc-thu-muc/03-templates.png) `Templates` — mẫu tài liệu mới |
| ![](05-cau-truc-thu-muc/04-chuot-phai-new-document.png) Chuột phải → *Create New Document* | ![](05-cau-truc-thu-muc/05-file-system-root.png) Thư mục gốc `/` |
| ![](05-cau-truc-thu-muc/06-thu-muc-he-thong-sai.png) Thư mục riêng của Sai: `/usr/share/sai`, `/etc/sai`, các lệnh `sai-*`, timer `sai-update` | |

## 6. Cấu hình ban đầu (trình cài đặt → lần đăng nhập đầu)

| | |
|---|---|
| ![](06-cau-hinh-ban-dau/01-installer-welcome.png) 1. Chào mừng | ![](06-cau-hinh-ban-dau/02-installer-language.png) 2. Ngôn ngữ (mặc định English) |
| ![](06-cau-hinh-ban-dau/03-installer-timezone.png) 3. Múi giờ (Asia/Ho_Chi_Minh) | ![](06-cau-hinh-ban-dau/04-installer-keyboard.png) 4. Bàn phím |
| ![](06-cau-hinh-ban-dau/05-installer-user.png) 5. Tài khoản người dùng | ![](06-cau-hinh-ban-dau/06-installer-disk.png) 6. Chọn ổ đĩa |
| ![](06-cau-hinh-ban-dau/07-installer-confirm-erase.png) 7. Xác nhận xóa ổ | ![](06-cau-hinh-ban-dau/08-installer-bootloader.png) 8. Bootloader |
| ![](06-cau-hinh-ban-dau/09-installer-summary.png) 9. Tóm tắt | ![](06-cau-hinh-ban-dau/10-installer-slide-intro.png) 10. Slideshow khi cài |
| ![](06-cau-hinh-ban-dau/11-installer-slide-office.png) Slide: Office | ![](06-cau-hinh-ban-dau/12-installer-slide-vietnamese.png) Slide: Tiếng Việt |
| ![](06-cau-hinh-ban-dau/13-installer-slide-updates.png) Slide: Tự cập nhật | ![](06-cau-hinh-ban-dau/14-installer-finished.png) Cài đặt hoàn tất |
| ![](06-cau-hinh-ban-dau/15-first-login.png) Đăng nhập lần đầu | ![](06-cau-hinh-ban-dau/16-settings-languages.png) Settings → Languages |

## Vấn đề phát hiện khi chụp (`99-van-de/`)

Không nên đưa các ảnh này vào tài liệu demo cho khách — đây là các lỗi cần sửa trước khi demo:

1. **Sau khi cài chỉ còn locale `en_US`** — `/etc/locale.gen` bị trình cài đặt ghi đè, `vi_VN` không được sinh;
   Settings → Languages chỉ có English, trái với trang Welcome/slide "Vietnamese fully preinstalled".
   (`installed-only-en_US-locale.png`)
2. **GRUB trên máy đã cài vẫn là theme + logo Linux Mint** (chỉ GRUB của ISO được brand). (`installed-grub-mint-theme.png`)
3. **Backgrounds chỉ có bộ "Linux Mint"** — `sai-dark.png`, `sai-light.png`, `wallpaper2.png` có trong máy nhưng không được
   đăng ký thành một bộ hình nền Sai. (`backgrounds-only-mint-collection.png`)
4. **Trình cài đặt liệt kê `zram0` (3 GB) như một ổ có thể cài.** (`installer-lists-zram0.png`)
5. Live session: user là `mint` (`/home/mint`) thay vì `sai`, múi giờ là `Etc/UTC` thay vì Asia/Ho_Chi_Minh.
6. Bộ gõ Lotus bật sẵn chế độ Tiếng Việt ở mỗi cửa sổ mới; khi thử trong máy ảo, phím <code>`</code> (như trang Welcome
   hướng dẫn) chỉ gõ ra dấu <code>`</code> chứ không bật/tắt bộ gõ — chỉ `Ctrl+Space` hoạt động. Nên kiểm tra lại trên máy thật.
7. GRUB của ISO: dòng hướng dẫn phía dưới đè lên chữ "SAI OS" trên ảnh nền; wordmark "SAI OS" trên hình nền desktop bị
   thanh taskbar và đồng hồ che một phần.
