<div align="center">

# 🎬 AI Video Studio

**ชุดสกิลและเครื่องมือตัดต่อวิดีโอ AI แบบ 100% Local — ฟรีทั้งหมด ไม่ใช้ API Key ไม่ต้องล็อกอิน**

[![Version](https://img.shields.io/badge/Version-v1.2.0-6366F1?style=for-the-badge)](CHANGELOG.md)
[![100% Local](https://img.shields.io/badge/Mode-100%25%20Local-10B981?style=for-the-badge&logo=windows&logoColor=white)](#)
[![Zero API Key](https://img.shields.io/badge/API%20Key-Zero%20Required-0EA5E9?style=for-the-badge&logo=letsencrypt&logoColor=white)](#)
[![Anti-AI Slop](https://img.shields.io/badge/Craft-Design%20First%20%7C%20Anti--AI%20Slop-EC4899?style=for-the-badge)](#)
[![GPU Accelerated](https://img.shields.io/badge/Whisper-CUDA%20Auto%20%2F%20CPU-76B900?style=for-the-badge&logo=nvidia&logoColor=white)](#)
[![License: All Rights Reserved](https://img.shields.io/badge/License-All%20Rights%20Reserved-EF4444?style=for-the-badge)](LICENSE)

*สร้างและพัฒนาโดย **[workkmnot-2001](https://github.com/workkmnot-2001)** · เรียกใช้งานข้ามทุกโปรเจกต์ด้วยคำสั่งเดียว `/ai-video-studio`*

[⚡ ติดตั้งใน 3 ขั้นตอน](#-ติดตั้งเร็ว-windows) · [🧩 สกิลและสคริปต์](#-สกิลและเครื่องมือทั้งหมด) · [📖 คู่มือภาษาไทย](docs/GUIDE_TH.md) · [📝 Prompt พร้อมใช้](#-prompt-พร้อมใช้งาน-refs) · [🔄 รับอัปเดต](#-การรับอัปเดตสกิลในอนาคต) · [📜 ประวัติเวอร์ชัน](CHANGELOG.md) · [⚖️ ลิขสิทธิ์](#-ลิขสิทธิ์และผู้จัดทำ)

</div>

---

## ✨ ทำอะไรได้บ้าง?

> [!TIP]
> พิมพ์ **`/ai-video-studio`** คำสั่งเดียวในโปรเจกต์ไหนก็ได้ ระบบจะเชื่อมทุกเครื่องมือเข้าด้วยกันให้อัตโนมัติ

> [!NOTE]
> 🎨 **Design First & Anti-AI Slop (มาตรฐานงานภาพในตัว):** ยึดหลักฟังเสียงพากย์และออกแบบจุดโฟกัส 1 อย่างต่อ beat ก่อนเขียนโค้ด — **ห้ามใส่แดชบอร์ดปลอม, การ์ดว่าง, fake command, decorative clicks, stock ไม่เกี่ยวข้อง หรือ glow ราคาถูก** และบังคับตรวจเฟรมจริงทุกครั้งก่อนส่งงาน

- 🎯 **แกะสไตล์ Reference อัตโนมัติ** — ดึงโทนสี จังหวะตัดต่อ ฟอนต์ และเลย์เอาต์จากคลิปต้นแบบ (`watch`)
- 🎙️ **ถอดเสียงไทย/อังกฤษระดับคำ** — แม่นระดับมิลลิวินาทีด้วย `faster-whisper (large-v3-turbo)` เลือก GPU CUDA หรือ CPU `int8` อัตโนมัติ
- 🔍 **หาภาพ ข่าว และ B-roll ฟรีอัตโนมัติ** — ค้นหา Web/News/Images/Videos, ดึงรูปจาก HTML, แคปหน้าข่าว JS (Chrome โหมดไร้คุกกี้), ตัด B-roll ปิดเสียง + สร้าง `credits.json` และ `media_plan.json`
- 🎨 **Motion Graphics + Camera Motion** — รองรับ **Remotion**, **HyperFrames**, **FFmpeg**, **Manim** พร้อม 2.5D Perspective, Slow Push-in, Punch-in, Ken Burns
- ✂️ **โหมด Dual-Output สำหรับ CapCut Desktop** — ทำแยกไม่ทับ Draft เดิม ได้ทั้งไฟล์ **MP4 60fps พร้อมโพสต์** และ **Draft ใหม่ (`AI_*_V2`)** แก้ต่อได้ในโปรแกรม
- 🔊 **มิกซ์เสียงมาตรฐาน `-14 LUFS` ในคำสั่งเดียว** — `master-audio` คลีนเสียงพากย์ + BGM sidechain ducking + SFX โลคัล (`earshot`) ไม่มี clipping
- 👀 **Real-Frame QC อัตโนมัติ** — `qc-frames` สร้าง Contact Sheet 2 fps + ภาพความละเอียดเต็มตามเวลาที่ระบุ + ตรวจ `ffprobe` & loudness JSON

---

## 🗺️ ภาพรวมเวิร์กโฟลว์

```mermaid
flowchart LR
    A["🎬 เสียงพากย์ / คลิป / Reference"] --> B["🧠 วิเคราะห์ & ถอดคำ<br/>watch + whisper-local"]
    B --> C["🔍 หาสื่อสาธารณะอัตโนมัติ<br/>media-research (0 API Key)"]
    C --> D["✨ Motion & Camera<br/>Remotion / HyperFrames / CapCut"]
    D --> E["🔊 มาสเตอร์เสียง -14 LUFS<br/>master-audio + earshot"]
    E --> F["✅ ตรวจเฟรมจริง<br/>qc-frames -> MP4 60fps"]
```

---

## ⚡ ติดตั้งเร็ว (Windows)

### 1️⃣ เครื่องมือพื้นฐาน (ลงเฉพาะตัวที่ยังไม่มี)
```powershell
winget install Gyan.FFmpeg yt-dlp.yt-dlp
```
*(หาก PowerShell บล็อก `npm` / `npx` ให้รันครั้งเดียว: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`)*

### 2️⃣ โคลนและติดตั้งชุดสกิล + สคริปต์ทั้งหมด
```powershell
git clone https://github.com/workkmnot-2001/ai-video-studio-repo.git
cd ai-video-studio-repo

# 💻 เครื่องทั่วไป (CPU):
.\install.ps1

# 🚀 เครื่องที่มีการ์ดจอ NVIDIA RTX (แนะนำ):
.\install.ps1 -WithCuda

# 🧩 ตัวเลือกเสริม: -WithWatch (ลงสกิล watch แกะคลิป) / -WithCapCut (ลง librosa)
.\install.ps1 -WithCuda -WithWatch
```

### 3️⃣ ตรวจสุขภาพระบบแล้วเริ่มใช้งานได้เลย!
```powershell
.\doctor.ps1
```
จากนั้นเปิด Terminal / แชตใหม่ แล้วพิมพ์ **`/ai-video-studio`** ในโฟลเดอร์งานไหนก็ได้

---

## 🧩 สกิลและเครื่องมือทั้งหมด

| ไอคอน | ชื่อสกิล / สคริปต์ | หน้าที่หลัก | ตำแหน่ง |
| :---: | :--- | :--- | :--- |
| 🎬 | **`/ai-video-studio`** | **สกิลแม่ตัวรวม** — คุมทั้ง pipeline (V1, V2 Revision, Anti-AI Slop, Anti-Static-Box QC Gate, Camera Motion, Dual-Output) | [`skills/ai-video-studio/SKILL.md`](skills/ai-video-studio/SKILL.md) |
| 📱 | **`hybrid-creator-capcut`** *(ใหม่ใน v1.2)* | สูตรตัดคลิปแนวตั้ง `9:16` แบบ **CapCut-First** แยก Video Overlay โปร่งใส `.mov` (ProRes 4444, 60 fps), Zero Auto Keyframes, ซับไทย 1 บรรทัดล็อกตำแหน่ง | [`skills/hybrid-creator-capcut/SKILL.md`](skills/hybrid-creator-capcut/SKILL.md) |
| 🔍 | **`media-research`** | ค้นหาสื่อสาธารณะ (Web/News/Image/Video), แคปข่าว JS, ตัด B-roll ปิดเสียง + `credits.json` & `media_plan.json` | [`skills/media-research/SKILL.md`](skills/media-research/SKILL.md) · [`scripts/media_research.py`](scripts/media_research.py) |
| ✂️ | **`ffmpeg-audio-cut`** | ตัดช่วงเงียบ, ถอดซับ Whisper, จับจังหวะเพลง, กฎเทคนิค **CapCut 10.x**, ส่งออก MP4 / CapCut Draft / FCPXML-OTIO | [`skills/ffmpeg-audio-cut/SKILL.md`](skills/ffmpeg-audio-cut/SKILL.md) · [`scripts/`](scripts/) |
| 🎨 | **`motion-graphics-router`** | เลือกและสั่งรันเอนจิน Motion Graphics (Remotion, HyperFrames, Motion Canvas, Revideo, Manim, FFmpeg) | [`skills/motion-graphics-router/SKILL.md`](skills/motion-graphics-router/SKILL.md) |
| 🔊 | **`master-audio`** *(ใหม่ใน v1.1)* | มาสเตอร์เสียงพากย์ + BGM sidechain ducking + SFX จบที่ `-14.0 LUFS` / `-1.5 dBTP` | [`scripts/master_audio.py`](scripts/master_audio.py) |
| 👀 | **`qc-frames`** *(ใหม่ใน v1.1)* | ดึง Contact Sheet 2 fps + เฟรมตามเวลา + ตรวจ `ffprobe` และ loudness สรุปเป็น JSON | [`scripts/qc_frames.py`](scripts/qc_frames.py) |
| 🩺 | **`doctor.ps1` / `update.ps1`** | ตรวจสุขภาพระบบทั้งหมด และดึงอัปเดตเวอร์ชันใหม่จากเจ้าของในคำสั่งเดียว | [`doctor.ps1`](doctor.ps1) · [`update.ps1`](update.ps1) |

<details>
<summary>🛠️ <b>คลิกเพื่อดูคำสั่ง CLI ที่เรียกใช้ได้ตรงจากทุก Terminal</b></summary>

```powershell
# 🎙️ ถอดเสียงไทย/อังกฤษระดับคำ -> JSON + SRT (เลือก CUDA/CPU อัตโนมัติ)
whisper-local "voiceover.mp3" --language th --out-dir "work"

# 🔍 ค้นหาข่าวภาษาไทย (ฟรี ไม่ใช้ API Key)
media-research search --type news --query "AI ปัญญาประดิษฐ์ เทคโนโลยี" --region th-th --max 5

# 🖼️ ดึงภาพจากลิงก์หรือสกัดภาพหลักจากหน้าบทความ
media-research fetch-image --url "<URL>" --out "assets\scene_01\001_img.jpg"

# 📸 แคปหน้าข่าว JS (ใช้ Chrome เดิมในเครื่อง โหมดไร้คุกกี้)
media-research screenshot --url "<ARTICLE_URL>" --out "assets\scene_01\002_news.png"

# 🎞️ โหลดเฉพาะช่วงวิดีโอสาธารณะแล้วตัดปิดเสียง
media-research fetch-video --url "<VIDEO_URL>" --out "assets\scene_02\003_broll.mp4" --start 10 --end 14

# 📋 รันทั้งโปรเจกต์ -> assets/scene_XX/, credits.json, media_plan.json
media-research plan-build --request beat_request.json --project-dir .

# 🔊 มาสเตอร์เสียงพากย์ + BGM ducking + SFX ที่ -14.0 LUFS
master-audio --vo "voice.mp3" --bgm "bgm.wav" --sfx "whoosh.wav@3.05:-14" --out "master_mix.wav"

# 👀 ดึง Contact Sheet 2 fps + เฟรมจุดเปลี่ยนฉาก + ตรวจ ffprobe/เสียง
qc-frames "exports\final.mp4" --timestamps "0.5,3.18,6.10" --out-dir "qc_out"
```

</details>

---

## 📝 Prompt พร้อมใช้งาน (`refs/`)

| เทมเพลต | ใช้เมื่อไหร่? | ไฟล์ |
| :--- | :--- | :--- |
| 🆕 **สร้างคลิปใหม่ (V1)** | เริ่มตัดคลิปใหม่จากเสียงพากย์/สคริปต์ + คลิป Reference | [`refs/01_prompt_v1_create.md`](refs/01_prompt_v1_create.md) |
| 🔁 **อัปเกรด V2 / Revision** | แก้เฉพาะช่วงเวลาที่มีโน้ต (`--changed-beats` ไม่โหลดซ้ำ) | [`refs/02_prompt_v2_upgrade.md`](refs/02_prompt_v2_upgrade.md) |
| 🎬 **CapCut Dual-Output + Camera** | มี CapCut Draft เดิมอยู่แล้ว อยากได้ทั้ง MP4 จบ + Draft ใหม่แยกไม่ทับของเดิม | [`refs/03_prompt_capcut_dual_output.md`](refs/03_prompt_capcut_dual_output.md) |
| 🔍 **หาสื่อล่วงหน้า (`media-research`)** | ให้ AI ช่วยเตรียมภาพ แคปข่าว B-roll + `credits.json` จาก SRT | [`refs/04_prompt_media_research.md`](refs/04_prompt_media_research.md) |
| 📄 **ตัวอย่าง `beat_request.json`** | โครงสร้าง JSON ต้นแบบสำหรับ `media-research plan-build` | [`refs/beat_request.example.json`](refs/beat_request.example.json) |

---

## 📚 เอกสารและคู่มือ (`docs/`)

- 🇹🇭 **[คู่มือใช้งานฉบับสมบูรณ์ (ภาษาไทย)](docs/GUIDE_TH.md)** — ขั้นตอนติดตั้ง คำสั่งทั้งหมด การตรวจสุขภาพ และวิธีแก้ปัญหาที่พบบ่อย
- 🏗️ **[Workflow Architecture & JSON Contracts](docs/WORKFLOW_ARCHITECTURE.md)** — แผนผังระบบ โครงสร้าง `credits.json` / `media_plan.json` และสเปกเสียง `-14 LUFS`
- 🧪 **[Tool Compatibility Matrix](docs/COMPATIBILITY_MATRIX.md)** — ตารางเทียบเครื่องมือ ผลทดสอบจริง และข้อจำกัดที่ทราบ
- 📜 **[CHANGELOG.md](CHANGELOG.md)** — บันทึกการอัปเดตแต่ละเวอร์ชัน (`v1.0.0`, `v1.1.0`)

---

## 🔄 การรับอัปเดตสกิลในอนาคต

> [!IMPORTANT]
> 🔒 **สิทธิ์การแก้ไขและปล่อยอัปเดต (Owner Only):** มีเพียง **[workkmnot-2001](https://github.com/workkmnot-2001)** เท่านั้นที่มีสิทธิ์แก้ไข พัฒนา และ push อัปเดตสกิลขึ้น Repository นี้ (ยืนยันผ่าน `.github/CODEOWNERS`)

สำหรับผู้ที่ได้รับอนุญาตให้ใช้งาน สามารถ **ดึงเวอร์ชันล่าสุดที่เจ้าของปล่อยอัปเดตแล้ว** มาติดตั้งบนเครื่องตัวเองได้ใน 1 คำสั่ง:

```powershell
cd ai-video-studio-repo
.\update.ps1              # ดึงอัปเดต + ติดตั้งสกิล/สคริปต์เวอร์ชันล่าสุดอัตโนมัติ
.\doctor.ps1              # เช็กความพร้อมหลังอัปเดต
```

---

## ⚖️ ลิขสิทธิ์และผู้จัดทำ

- **AI Video Studio** สร้างและพัฒนาโดย **[workkmnot-2001](https://github.com/workkmnot-2001)**
- **ลิขสิทธิ์ (All Rights Reserved — Personal & Authorized Use Only):** Copyright © 2026 **workkmnot-2001** สงวนลิขสิทธิ์ทั้งหมด (ดูรายละเอียดใน [LICENSE](LICENSE))
- **ห้ามนำไปแจกจ่ายต่อ เผยแพร่ซ้ำ ขาย หรือส่งต่อโดยไม่ได้รับอนุญาตเป็นลายลักษณ์อักษรจากเจ้าของผลงาน**
