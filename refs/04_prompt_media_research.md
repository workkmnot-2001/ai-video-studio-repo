# Prompt Template 04 — เรียกใช้ `media-research` แยกเพื่อเตรียมสื่อก่อนตัดต่อ

ใช้เมื่อต้องการให้ Agent ค้นหา/ดาวน์โหลด/คัดเลือกภาพ แคปข่าว และ B-roll จากสคริปต์หรือ SRT ล่วงหน้า:

```text
ใช้สกิล media-research จากสคริปต์/ไฟล์ SRT นี้ @[path/to/subtitles.srt]

- จัดกลุ่มประโยคเป็น story beats ที่มีความหมาย (ไม่ต้องบังคับ 1 รูปต่อ 1 บรรทัดซับ)
- ค้นหาและดาวน์โหลดสื่อสาธารณะแบบไม่ใช้ API key / ไม่ล็อกอิน:
  - ใช้รูปภาพสำหรับระบุตัวบุคคล/วัตถุ
  - ใช้แคปหน้าข่าวจริง (JS screenshot) สำหรับอ้างอิงข่าว/ตัวเลข
  - ใช้คลิป B-roll ปิดเสียง (ตัดเฉพาะช่วง 3–5 วิ) สำหรับภาพเคลื่อนไหว
- เก็บไฟล์ที่ผ่านการตรวจสายตาจริงไว้ใน assets/scene_XX/ พร้อม credits.json (ใช้ลิงก์หน้าต้นฉบับ ไม่ใช่ CDN และตั้ง auto_credit_overlay: false) และ media_plan.json
- หากเว็บไหนติด paywall / CAPTCHA / Cloudflare ให้ข้ามทันทีแล้วหาแหล่งถัดไปหรือคืนค่า FALLBACK_LOCAL
```

ดูตัวอย่างไฟล์อินพุตได้ที่ [beat_request.example.json](beat_request.example.json)
