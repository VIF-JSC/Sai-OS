# Committed artwork sources

`brand/apply.py --glass-only` builds the default wallpaper (`default.png`, 3840×2160),
its JPEG copies and the login-screen variant (`greeter.png`) from the file below, so
the build can be reproduced without the designer's uncommitted `brand/tmp/` set.

| File | SHA-256 | Origin |
|---|---|---|
| `wallpaper-light-blue-glass-4k.png` | `a8187a42e7bd368500fd750a598be558f6dd4ec04f76e7ea3aeafcaa49811e1f` | AI-generated light-blue liquid-glass render (1344×756, first upscaled to 1920×1080 as `wallpaper-light-blue-clean.png`), upscaled to 7680×4320 with Real-ESRGAN `realesrgan-x4plus` (realesrgan-ncnn-vulkan 20220424) and downscaled with Lanczos to 3840×2160. No logo or text. Approved by the project owner on 2026-12-19. |
