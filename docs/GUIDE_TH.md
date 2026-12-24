# 📖 คู่มือใช้งาน AI Video Studio (`/ai-video-studio` · `v2.1.0`)

> **จัดทำโดย:** [workkmnot-2001](https://github.com/workkmnot-2001) · **ลิขสิทธิ์:** All Rights Reserved © 2026 **workkmnot-2001** (เฉพาะส่วนตัวและผู้ได้รับอนุญาต — ห้ามแจกจ่ายต่อ)

คู่มือนี้สรุปวิธีติดตั้ง โครงสร้างการทำงาน คำสั่ง CLI วิธีอัปเดต และเทคนิคใช้งานชุดสกิลตัดต่อวิดีโอ AI แบบ **100% Local (ฟรีทั้งหมด ไม่ใช้ API Key ไม่ล็อกอิน)** ข้ามทุกโปรเจกต์

---

## 🚀 1. การติดตั้งบนเครื่องใหม่ (Windows)

### ✅ สิ่งที่ต้องมีบนเครื่อง
1. **Python 3.11+**, **Node.js 22+**, **Git**
2. **FFmpeg & FFprobe** + **yt-dlp** (ติดตั้งผ่าน `winget`):
   ```powershell
   winget install Gyan.FFmpeg yt-dlp.yt-dlp
   ```
3. **ปลดล็อก PowerShell** เพื่อให้รัน `npm` / `npx` ได้ตรง ๆ ไม่ติด `.ps1`:
   ```powershell
   Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
   ```
4. **เบราว์เซอร์เดิมบนเครื่อง** (Google Chrome หรือ Microsoft Edge) — `Playwright` จะเรียกใช้ Chrome/Edge เดิมในเครื่องแบบโหมดไร้คุกกี้ ไม่ต้องโหลดเบราว์เซอร์ซ้ำ

### 📦 รันตัวติดตั้ง
```powershell
git clone https://github.com/workkmnot-2001/ai-video-studio-repo.git
cd ai-video-studio-repo

# 💻 เครื่องทั่วไป (CPU):
.\install.ps1

# 🚀 เครื่องที่มีการ์ดจอ NVIDIA RTX (แนะนำ — ถอดเสียง Whisper เร็วกว่ามาก):
.\install.ps1 -WithCuda

# 🧩 ตัวเลือกเสริม: ลงสกิล watch แกะคลิป + librosa เพิ่มในครั้งเดียว
.\install.ps1 -WithCuda -WithWatch -WithCapCut

# 🩺 ตรวจสุขภาพระบบหลังติดตั้ง:
.\doctor.ps1
```

> [!IMPORTANT]
> สคริปต์ `install.ps1` จะคัดลอก Global Skills ไปที่ `%USERPROFILE%\.gemini\config\skills\`, คัดลอกสคริปต์ Python, สร้าง `.venv` และเพิ่มคำสั่ง `whisper-local`, `media-research`, `master-audio`, `qc-frames`, `watch-video` เข้า User `PATH` ให้อัตโนมัติ หลังติดตั้งเสร็จให้ **เปิด Terminal หรือแชตใหม่** 1 ครั้ง

---

## 🧩 2. โครงสร้างสกิลทั้งหมด

| ไอคอน | สกิล | บทบาท |
| :---: | :--- | :--- |
| 🎬 | **`/ai-video-studio`** | ตัวแม่รวมทุกขั้นตอน (v2.1 Progressive Disclosure) — Router กระชับ + `references/` โหลดเฉพาะงาน ลดโทเคน/Context โดยเก็บมาตรฐาน Creative Director, Visual Compositing V3.1, Style Memory, Motion, Sound & Self-Review ครบ 100% |
| 📱 | **`hybrid-creator-capcut`** | สูตรตัดคลิปแนวตั้ง `9:16` แบบ CapCut-First แยก Video Overlay โปร่งใส `.mov` ProRes 4444, ซับไทยล็อกตำแหน่ง, Zero Auto Keyframes |
| 🔍 | **`media-research`** | ค้นหาสื่อสาธารณะ 0 API Key + `media-library` ประเมินคุณภาพ/กันภาพไม่ตรงบริบท/ดัชนีโลคัล + `credits.json` & `media_plan.json` |
| ✂️ | **`ffmpeg-audio-cut`** | ตัดช่วงเงียบ, Whisper CUDA/CPU, `sound-director` + `master-audio` (`-14 LUFS`, stems, denoise), กฎ CapCut 10.x, FCPXML/OTIO |
| 🎨 | **`motion-graphics-router`** | เลือกเอนจิน Motion Graphics (Remotion + `motionPrimitives.ts`, HyperFrames, FFmpeg, Motion Canvas, Revideo, Manim) |

---

## 💻 3. คำสั่ง CLI ที่ใช้บ่อย

### 🎙️ ถอดเสียงไทย/อังกฤษ พร้อม Word-Level Timestamps
```powershell
whisper-local "path\to\voiceover.mp3" --language th --out-dir "work"
# หรือ --language auto / en
```
- ผลลัพธ์: `<name>.transcript.json` (เวลาแม่นระดับคำ) และ `<name>.srt`

### 🔍 ค้นหาและดาวน์โหลดสื่อสาธารณะ (Zero API Key)
```powershell
# 📰 ค้นหาข่าวภาษาไทย
media-research search --type news --query "AI ปัญญาประดิษฐ์ เทคโนโลยี" --region th-th --max 5

# 🖼️ ค้นหารูปภาพ
media-research search --type images --query "AI data center server rack" --max 5

# ⬇️ ดึงรูปจากลิงก์ภาพตรง หรือสกัดภาพหลักจากหน้าบทความ HTML
media-research fetch-image --url "<URL>" --out "assets\scene_01\001_subject.jpg"

# 📸 แคปหน้าข่าวที่ต้องเรนเดอร์ด้วย JavaScript (โหมดไร้คุกกี้/ไม่ล็อกอิน)
media-research screenshot --url "<ARTICLE_URL>" --out "assets\scene_01\002_news.png"

# 🎞️ โหลดเฉพาะช่วงเวลาของวิดีโอสาธารณะและตัดปิดเสียงด้วย FFmpeg
media-research fetch-video --url "<VIDEO_URL>" --out "assets\scene_02\003_broll.mp4" --start 10 --end 14

# 📋 รันทั้งโปรเจกต์จาก beat_request.json (สร้าง assets/, credits.json, media_plan.json)
media-research plan-build --request beat_request.json --project-dir .

# 🔁 โหมดแก้เฉพาะบางช่วง (Revision — ไม่โหลดช็อตเดิมซ้ำ)
media-research plan-build --request beat_request.json --project-dir . --changed-beats beat_3
```

### 🔊 มาสเตอร์เสียง `-14.0 LUFS` และตรวจเฟรมจริง QC *(ใหม่ใน v1.1.0)*
```powershell
# มาสเตอร์เสียงพากย์ + BGM sidechain ducking + SFX จบที่ -14.0 LUFS
master-audio --vo "voiceover.mp3" --bgm "bgm.wav" --sfx "whoosh.wav@3.05:-14" --out "master_mix.wav"

# ดึง Contact Sheet 2 fps + เฟรมจุดสำคัญ + ตรวจ ffprobe/ความดัง -> qc_report.json
qc-frames "exports\final.mp4" --timestamps "0.5,3.18,6.10" --out-dir "qc_out"
```

---

## 🛡️ 4. กฎความปลอดภัยและคุณภาพงาน (Built-in)

1. 🎯 **Design First & Anti-AI Slop:** ออกแบบตามเนื้อหาคำพูดจริง 1 จุดโฟกัสต่อจังหวะ ไม่ใส่แดชบอร์ดปลอมหรือเอฟเฟกต์เรืองแสงราคาถูก
2. 🔒 **ห้ามเขียนทับ CapCut Draft เดิม:** โหมด Dual-Output จะสร้าง Draft ใหม่แยกต่างหาก (เช่น `AI_93_V2`) พร้อมเรนเดอร์ MP4 60fps (`-14 LUFS`) และเตือนให้ปิด CapCut Desktop ก่อนเขียนไฟล์ทุกครั้ง
3. 📜 **เครดิตและการเคารพข้อจำกัดเว็บ:** บันทึก `credits.json` (ใช้ URL หน้าต้นฉบับ ไม่ใช่ CDN ชั่วคราว) โดยปิดเครดิตบนจออัตโนมัติ (`auto_credit_overlay: false`); ข้าม paywall, CAPTCHA, Cloudflare, DRM ทันทีโดยไม่บายพาส และมี SSRF guard กัน IP ภายในเครื่อง
4. 👀 **Real-Frame QC บังคับทุกครั้ง:** เรนเดอร์เสร็จต้องดึงเฟรมจริง 2 fps มาตรวจสระ/วรรณยุกต์ไทยซ้อน (เช่น `ั่`, `ี่`), ขอบภาพ, เคอร์เซอร์, และเฟรมว่างระหว่างทรานซิชันก่อนส่งงาน

---

## 🔄 5. การรับอัปเดตสกิลเมื่อมีเวอร์ชันใหม่

> [!IMPORTANT]
> 🔒 **Owner Only:** การแก้ไขและปล่อยอัปเดตสกิลบน Repository นี้ **จำกัดสิทธิ์เฉพาะ [workkmnot-2001](https://github.com/workkmnot-2001) เพียงผู้เดียวเท่านั้น**

ผู้ใช้งานที่ได้รับอนุญาตสามารถดึงเวอร์ชันล่าสุดที่เจ้าของปล่อยออกมาแล้วไปอัปเดตบนเครื่องตัวเองได้ใน 1 คำสั่ง:

```powershell
cd ai-video-studio-repo
.\update.ps1
.\doctor.ps1
```
> [!TIP]
> สคริปต์ `update.ps1` จะเช็กให้อัตโนมัติว่า `requirements.txt` เปลี่ยนหรือไม่ (ถ้าไม่เปลี่ยนจะอัปเดตเฉพาะสกิล/สคริปต์ใน ~1 วิ)

---

## 🧰 6. แก้ปัญหาที่พบบ่อย

<details>
<summary>⚠️ <b>PyAV error: <code>open() got an unexpected keyword argument 'metadata_errors'</code></b></summary>

เกิดจาก PyAV 17+ ไม่เข้ากับ `faster-whisper 1.2.x` — ใน `requirements.txt` ล็อก `av<17` ไว้แล้ว และ `whisper_cut.py` ถอดเสียงผ่าน FFmpeg โดยตรงเพื่อเลี่ยงปัญหานี้
</details>

<details>
<summary>⚠️ <b>PowerShell บล็อก <code>npm.ps1</code> / <code>npx.ps1</code></b></summary>

รันครั้งเดียว: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` หรือใช้ `npm.cmd` / `npx.cmd` แทน
</details>

<details>
<summary>⚠️ <b>Remotion เรนเดอร์ไม่เห็นไฟล์เสียงหรือรูปที่เพิ่งแก้</b></summary>

เติม `--bundle-cache=false` ตอนรัน `npx remotion render ... --bundle-cache=false`
</details>

<details>
<summary>⚠️ <b>สระ/วรรณยุกต์ไทยขาดขอบบนในป้ายหรือ Masked Text</b></summary>

ใช้ฟอนต์ไทยจริง (`LINE Seed Sans TH`, `IBM Plex Sans Thai`, `Prompt`, `Tahoma`) และเผื่อ `paddingTop >= 20px` ในกล่อง `overflow: hidden`
</details>

---

<div align="center">
<sub>© 2026 <b>workkmnot-2001</b> · AI Video Studio · All Rights Reserved (Personal & Authorized Use Only — ห้ามแจกจ่ายต่อ)</sub>
</div>
