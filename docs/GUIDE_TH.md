# คู่มือใช้งาน AI Video Studio (`/ai-video-studio`)

คู่มือนี้สรุปวิธีติดตั้ง โครงสร้างการทำงาน คำสั่ง CLI และเทคนิคการใช้งานชุดสกิลตัดต่อวิดีโอ AI แบบ **100% Local (ฟรีทั้งหมด ไม่ใช้ API Key ไม่ล็อกอิน)** ข้ามทุกโปรเจกต์

---

## 1. การติดตั้งบนเครื่องใหม่ (Windows)

### ข้อกำหนดเบื้องต้น
1. **Python 3.11+**, **Node.js 22+**, **Git**
2. **FFmpeg & FFprobe** + **yt-dlp** (ติดตั้งผ่าน `winget`):
   ```powershell
   winget install Gyan.FFmpeg yt-dlp.yt-dlp
   ```
3. **ปลดล็อก PowerShell** เพื่อให้รัน `npm` / `npx` ได้ตรง ๆ ไม่ติด `.ps1`:
   ```powershell
   Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
   ```
4. **เบราว์เซอร์เดิมบนเครื่อง** (Google Chrome หรือ Microsoft Edge) — `Playwright` จะเรียกใช้ Chrome/Edge เดิมในเครื่องแบบโหมดไม่ระบุตัวตน ไม่ต้องโหลดเบราว์เซอร์ซ้ำ

### ขั้นตอนรันตัวติดตั้ง
```powershell
git clone https://github.com/workkmnot-2001/ai-video-studio-repo.git
cd ai-video-studio-repo

# เครื่องทั่วไป (CPU):
.\install.ps1

# เครื่องที่มีการ์ดจอ NVIDIA RTX (แนะนำ — ถอดเสียง Whisper เร็วกว่ามาก):
.\install.ps1 -WithCuda
```

สคริปต์จะดำเนินการให้ครบอัตโนมัติ:
- คัดลอก Global Skills ทั้ง 4 ตัวไปยัง `%USERPROFILE%\.gemini\config\skills\`
- คัดลอกสคริปต์ Python ทั้ง 5 ไฟล์ไปยัง `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\scripts\`
- สร้าง `.venv` และติดตั้ง dependencies ตาม `requirements.txt`
- สร้างคำสั่ง `.cmd` (`whisper-local`, `media-research`, `watch-video`) และเพิ่มเข้า User `PATH`

---

## 2. โครงสร้างสกิลทั้งหมด

| สกิล | บทบาท |
| --- | --- |
| **`/ai-video-studio`** | ตัวแม่รวมทุกขั้นตอน — เรียกชื่อนี้ชื่อเดียวจบในทุกโปรเจกต์ |
| **`media-research`** | ค้นหา Web/News/Images/Videos, ดึงรูปจาก HTML, แคปข่าว JS, ตัด B-roll ปิดเสียง + สร้าง `credits.json` และ `media_plan.json` |
| **`ffmpeg-audio-cut`** | ตัดช่วงเงียบ, ถอดซับระดับคำด้วย Whisper, จับจังหวะเพลง, ส่งออก MP4 / CapCut Draft / FCPXML-OTIO |
| **`motion-graphics-router`** | เลือกเอนจิน Motion Graphics ที่เหมาะสม (Remotion, HyperFrames, FFmpeg, Motion Canvas, Revideo, Manim) |

---

## 3. คำสั่ง CLI ที่ใช้บ่อย

### ถอดเสียงไทย/อังกฤษ พร้อม Word-Level Timestamps
```powershell
whisper-local "path\to\voiceover.mp3" --language th --out-dir "work"
# หรือ --language auto / en
```
ผลลัพธ์: `<name>.transcript.json` (เวลาแม่นระดับคำ) และ `<name>.srt`

### ค้นหาและดาวน์โหลดสื่อสาธารณะ (Zero API Key)
```powershell
# ค้นหาข่าวภาษาไทย
media-research search --type news --query "AI ปัญญาประดิษฐ์ เทคโนโลยี" --region th-th --max 5

# ค้นหารูปภาพ
media-research search --type images --query "AI data center server rack" --max 5

# ดึงรูปจากลิงก์ภาพตรง หรือสกัดภาพหลักจากหน้าบทความ HTML
media-research fetch-image --url "<URL>" --out "assets\scene_01\001_subject.jpg"

# แคปหน้าข่าวที่ต้องเรนเดอร์ด้วย JavaScript (โหมดไร้คุกกี้/ไม่ล็อกอิน)
media-research screenshot --url "<ARTICLE_URL>" --out "assets\scene_01\002_news.png"

# โหลดเฉพาะช่วงเวลาของวิดีโอสาธารณะและตัดปิดเสียงด้วย FFmpeg
media-research fetch-video --url "<VIDEO_URL>" --out "assets\scene_02\003_broll.mp4" --start 10 --end 14

# รันทั้งโปรเจกต์จาก beat_request.json (สร้าง assets/, credits.json, media_plan.json)
media-research plan-build --request beat_request.json --project-dir .

# โหมดแก้เฉพาะบางช่วง (Revision — ไม่โหลดช็อตเดิมซ้ำ)
media-research plan-build --request beat_request.json --project-dir . --changed-beats beat_3
```

---

## 4. กฎความปลอดภัยและคุณภาพงาน (Built-in)

1. **Anti-AI Slop:** ออกแบบตามเนื้อหาคำพูดจริง 1 จุดโฟกัสต่อจังหวะ ไม่ใส่แดชบอร์ดลอย ๆ หรือเอฟเฟกต์เรืองแสงราคาถูก
2. **ห้ามเขียนทับ CapCut Draft เดิม:** โหมด Dual-Output จะสร้าง Draft ใหม่แยกต่างหาก (เช่น `AI_93_V2`) พร้อมเรนเดอร์ MP4 60fps (`-14 LUFS`) และเตือนให้ปิด CapCut Desktop ก่อนเขียนไฟล์ทุกครั้ง
3. **เครดิตและการเคารพข้อจำกัดเว็บ:** ไม่กรอง stock license แต่บันทึก `credits.json` (URL หน้าต้นฉบับ ไม่ใช่ CDN ชั่วคราว) และปิดเครดิตบนจออัตโนมัติ (`auto_credit_overlay: false`); ข้าม paywall, CAPTCHA, Cloudflare, DRM ทันทีโดยไม่บายพาส และมี SSRF guard กันลิงก์ IP ภายในเครื่อง
4. **Real-Frame QC บังคับทุกครั้ง:** เรนเดอร์เสร็จต้องดึงเฟรมจริง 2 fps มาตรวจสระ/วรรณยุกต์ไทยซ้อน (เช่น `ั่`, `ี่`), ขอบภาพ, เคอร์เซอร์, และเฟรมว่างระหว่างทรานซิชันก่อนส่งงาน

---

## 5. แก้ปัญหาที่พบบ่อย

- **`TypeError: av.open() got an unexpected keyword argument 'metadata_errors'`**: เกิดจาก PyAV 17+ กับ `faster-whisper 1.2.x` — ใน `requirements.txt` ล็อก `av<17` ไว้แล้ว และ `whisper_cut.py` ถอดเสียงผ่าน FFmpeg โดยตรงเพื่อเลี่ยงบั๊กนี้
- **PowerShell รัน `npm` / `npx` ไม่ได้**: รัน `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` หรือใช้ `npm.cmd` / `npx.cmd`
- **Remotion เรนเดอร์ไม่เห็นไฟล์เสียง/รูปที่เพิ่งแก้**: เติม `--bundle-cache=false` ตอนสั่ง `npx remotion render`
- **สระ/วรรณยุกต์ไทยขาดขอบบนในป้ายหรือ masked text**: ใช้ฟอนต์ไทยจริง (`LINE Seed Sans TH`, `IBM Plex Sans Thai`, `Prompt`, `Tahoma`) และเผื่อ `paddingTop >= 20px` ในกล่อง `overflow: hidden`
