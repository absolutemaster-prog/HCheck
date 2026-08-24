# HCheck Web

เว็บหลักของระบบ HCheck สำหรับรวมหน้าพนักงานและหน้าผู้ดูแลไว้ใน Vue application เดียว

## สถานะการรวมแอป

- `frontend` เป็น canonical web application และเป็นเป้าหมายสำหรับ build/deploy
- หน้าผู้ดูแลอยู่ใต้ `/admin/*`
- URL เดิมมี temporary redirects เพื่อให้ลิงก์เดิมยังใช้งานได้ระหว่างการย้าย
- หน้า public/employee ถูกย้ายเข้ามาแล้ว และ `frontend-user` ยังเก็บไว้เป็น source reference จนกว่าจะทดสอบ flow กับ backend ครบ
- User และ Admin ใช้ server-side opaque session ผ่าน HttpOnly cookie พร้อม CSRF protection

## คำสั่งสำหรับพัฒนา

```sh
npm ci
npm run dev
npm run build
npm run preview
```

ระหว่างพัฒนา Vite จะ proxy `/api` และ `/static` ไปยัง backend ที่ `http://localhost:8000`

## เส้นทางหลัก

```text
/admin/dashboard
/admin/import
/admin/manage/personnel
/admin/manage/vaccinations
/admin/manage/immunities
/admin/campaigns
/admin/evidence
/login
/bind
/me
/me/upload
```

ห้ามเก็บ session, employee identity หรือ role ใน localStorage; auth state จะโหลดจาก `/api/v1/auth/me`
