# คู่มือระบบตรวจคุณภาพ (Self-Review & Anti-AI Slop 2.0), แก้ปัญหา และการย้อนเวอร์ชัน

## 1. ระบบตรวจเฟรมจริงและซ่อมอัตโนมัติ (`self-review`)

ระบบจะตรวจไฟล์วิดีโอที่เรนเดอร์จริง (ไม่ใช่แค่ตรวจโค้ด) ตามลูป:
`PLAN → EDIT → PREVIEW → INSPECT ACTUAL OUTPUT → REPAIR (สูงสุด 3 รอบ) → RE-VALIDATE → FINAL EXPORT`

### คำสั่งใช้งาน
```powershell
self-review "exports\final.mp4" `
  --out-dir "qc_out" `
  --srt "work\subtitles.srt" `
  --beat-plan "work\beat_plan.json" `
  --storyboard "work\storyboard.json" `
  --creative-brief "work\creative_brief.json" `
  --repair --max-cycles 3
```

### สิ่งที่ตรวจสอบอัตโนมัติ
- **ภาพและไทม์ไลน์:** เฟรมแรก/เฟรมสุดท้าย, Contact Sheet 2 fps, เฟรมดำ (black frame), เฟรมค้าง (>2.5 วิ), อาการกระพริบ (flicker), กับดักกรอบนิ่ง (Static-Box Trap), ความคมชัด
- **เสียง:** เสียงหาย, เสียงแตก/clipping (`> -0.5 dBTP`), ความดังหลุดเกณฑ์ `-14 LUFS`, ช่วงเงียบผิดปกติ (>2.2 วิ)
- **ภาษาไทยและเนื้อหา:** สระ/วรรณยุกต์ไทยลอย (`ั่`, `ี่`), อักขระที่ฟอนต์ `LINE Seed Sans TH App` ไม่มี (`→`, `⚠`), ซับยาวล้นจอ `9:16`, ซับซ้อนเวลา, ตัวเลขสำคัญหายไปจากซับ
- **Anti-AI Slop 2.0:** ตรวจความยาวฉากเท่ากันเป๊ะแบบ PowerPoint, เลย์เอาต์ซ้ำเกิน 3 ฉากติด, transition ซ้ำ, ซูมทุกฉาก, และ whoosh ถี่เกินไป

### เกณฑ์คะแนน (`quality_score.json`)
- **90–100:** ผ่านเกณฑ์พร้อมส่งมอบ (`ELIGIBLE_FOR_DELIVERY`)
- **80–89:** ต้องปรับแก้เฉพาะจุด (`TARGETED_IMPROVEMENT_REQUIRED`)
- **ต่ำกว่า 80:** ต้องออกแบบช่วงที่มีปัญหาใหม่ (`REDESIGN_PROBLEMATIC_SECTIONS`)
- **Critical Blockers:** หากพบข้อผิดพลาดร้ายแรง (ไฟล์เสีย, เสียงหาย, เสียงแตก, ตัวเลขสำคัญผิด/หาย, เฟรมดำ, สระไทยขาด, Static-Box Trap) ระบบจะ **บล็อกไม่ให้ผ่านทันที** ไม่ว่าคะแนนรวมจะสูงเท่าไร และจะแยกหมวดที่ยังไม่ได้ประเมินเชิงสร้างสรรค์ (`unassessed_categories`) ออกอย่างตรงไปตรงมาโดยไม่เมกคะแนน

---

## 2. การจัดการความจำสไตล์ส่วนตัว (`style-memory`)
ข้อมูลเก็บไว้ที่ `%USERPROFILE%\.gemini\antigravity\scratch\video-studio\memory\style_memory.json` (อยู่นอก Git Repo ไม่ถูก push ขึ้นออนไลน์)

```powershell
# ตั้งค่าเฉพาะแบรนด์ (แยกอิสระ ไม่ปนกัน)
style-memory set --scope brand --profile "BrandA" --category colors --value '{"accent":"#10B981"}'

# ดูค่าที่ระบบจะใช้งานจริงตามลำดับความสำคัญ 6 ชั้น
style-memory resolve --brand "BrandA" --platform tiktok

# ปิด/เปิด, ลืม, รีเซ็ต, ส่งออก/นำเข้า
style-memory toggle --state disable
style-memory forget --scope brand --profile "BrandA"
style-memory export --out "backup_memory.json"
```

---

## 3. การแก้ปัญหาเบื้องต้น (Troubleshooting)

| อาการที่พบ | สาเหตุ & วิธีแก้ |
| :--- | :--- |
| รันคำสั่ง CLI ใหม่ (`creative-director`, `self-review` ฯลฯ) ไม่เจอ | รัน `.\install.ps1 -SkipVenv -SkipPath` แล้วเปิด Terminal ใหม่ หรือรันผ่าน `.\doctor.ps1` |
| `av >= 17` ขึ้น `[WARN]` ใน `doctor.ps1` | ปกติและปลอดภัย เพราะ `whisper_cut.py` ถอดเสียงผ่าน FFmpeg โดยตรงแทน PyAV |
| เครื่องไม่มีการ์ดจอ NVIDIA | ระบบสลับไปใช้ `CPU int8` และ `libx264` อัตโนมัติ ไม่ต้องตั้งค่าเพิ่ม |
| Draft CapCut ไม่เปลี่ยนหรือหายหลังเขียนทับ | ต้องปิด `CapCut.exe` ให้สนิทก่อนเสมอ และตรวจสอบว่าสร้างเป็นชื่อใหม่ `AI_*` |

---

## 4. การอัปเกรดจาก v1.x และการย้อนเวอร์ชัน (Migration & Rollback)

### อัปเกรดจาก v1.x -> v2.0
1. คำสั่งเดิมทั้งหมด (`whisper-local`, `media-research`, `master-audio`, `qc-frames`, `watch-video`, `/ai-video-studio`) ใช้งานได้เหมือนเดิม 100%
2. รัน `.\install.ps1 -SkipVenv -SkipPath` เพื่อติดตั้งสกิลและเครื่องมือ v2.0 (ไม่ลบข้อมูลส่วนตัวใน `memory/` และ `media_library/`)
3. รัน `.\doctor.ps1` เพื่อยืนยันว่าผ่านครบทุกตัว

### การย้อนกลับไปเวอร์ชันก่อนหน้า (Rollback to `v1.2.0`)
```powershell
cd ai-video-studio-repo
git checkout v1.2.0
.\install.ps1 -SkipVenv -SkipPath
.\doctor.ps1
```
*(หากต้องการกลับมาเวอร์ชันล่าสุดให้รัน `git checkout main` แล้วรัน `.\install.ps1 -SkipVenv -SkipPath`)*
