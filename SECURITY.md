# HCheck Security Runbook

ระบบนี้จัดการข้อมูลสุขภาพและข้อมูลระบุตัวบุคคล จึงต้องใช้ข้อกำหนดต่อไปนี้ก่อนเปิดใช้งานจริง

## ข้อกำหนดบังคับสำหรับ Production

- ตั้ง `APP_ENV=production`
- ให้ทั้ง `FRONTEND_URL` และ `LINE_REDIRECT_URI` ใช้ HTTPS เท่านั้น
- ตั้ง `COOKIE_SECURE=true`
- ตั้ง `ALLOWED_HOSTS` เป็น hostname จริงแบบเจาะจง
- ให้ frontend และ `/api` อยู่ same-origin ผ่าน reverse proxy
- ห้ามเปิด PostgreSQL หรือที่เก็บหลักฐานออก Internet
- ใช้ database user เฉพาะแอปและรหัสผ่านที่สุ่มยาว ห้ามใช้ `postgres/postgres`
- รัน `database/001_auth_security.sql` ก่อนเริ่ม backend รุ่นนี้
- เก็บ `EVIDENCE_STORAGE_DIR` บน encrypted persistent volume ที่มี backup และ access control
- ตั้ง rate limit ที่ reverse proxy สำหรับ password login/change, `/api/v1/auth/line`, callback และ `/api/v1/auth/bind`
- ตั้ง Content Security Policy ที่ frontend: `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'`
- จำกัด log ไม่ให้บันทึก cookie, OAuth code, state, CSRF token, LINE ID หรือ request body ที่มีข้อมูลสุขภาพ

Backend จะปฏิเสธการเริ่มทำงานใน production หาก HTTPS/cookie config ไม่ปลอดภัย หรือยังไม่มี security migration

## การกำหนด Admin คนแรก

ตรวจตัวตนและให้บุคคลนั้นผูก LINE สำเร็จก่อน จากนั้นจึงรันด้วยผู้ดูแลฐานข้อมูล:

```sql
UPDATE personnel
SET role = 'admin'
WHERE employee_id = 'รหัสพนักงานที่ตรวจสอบแล้ว'
  AND line_user_id IS NOT NULL;
```

ห้ามเปิด endpoint สำหรับให้ผู้ใช้เลื่อน role ของตัวเอง และควรมีผู้อนุมัติอย่างน้อยสองคนสำหรับการเพิ่ม Admin ใน production

## Session และการตอบสนองเหตุการณ์

- Session หมดอายุเมื่อไม่ใช้งาน 30 นาที และมีอายุสูงสุด 8 ชั่วโมง
- การ login ใหม่จะ revoke session เก่าของบัญชีนั้น
- หากสงสัยว่า cookie รั่ว ให้ revoke ทันที:

```sql
UPDATE auth_sessions
SET revoked_at = CURRENT_TIMESTAMP
WHERE personnel_id = 'PERSONNEL_UUID'
  AND revoked_at IS NULL;
```

- หาก LINE account หรือข้อมูลผูกบัญชีถูกแก้ไขโดยมิชอบ ให้ revoke session และตั้ง `line_user_id = NULL` หลังยืนยันตัวบุคคล
- เก็บ audit log ของการอ่าน/แก้ไขข้อมูลสุขภาพ การอนุมัติหลักฐาน การ import และการจัดการ Admin ก่อน production

## หลักฐานเดิม

ระบบใหม่ไม่ให้บริการไฟล์ผ่าน `/static` และไฟล์ใหม่จะอ่านผ่าน endpoint ที่ตรวจ owner/role เท่านั้น หากเคยมีไฟล์ใน `backend/static/uploads` ต้องย้ายเข้า private storage และอัปเดต URL ในฐานข้อมูลก่อน deploy
