<template>
  <div>
    <div class="mb-8">
      <h1 class="text-2xl font-bold text-foreground">จัดการพนักงาน</h1>
      <p class="text-sm text-foreground/50 mt-1">ค้นหา แก้ไข และลบข้อมูลพนักงาน</p>
    </div>

    <!-- Search -->
    <div class="mb-6">
      <div class="relative max-w-md">
        <svg class="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-foreground/30" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
          <path stroke-linecap="round" stroke-linejoin="round" d="M21 21l-5.197-5.197m0 0A7.5 7.5 0 105.196 5.196a7.5 7.5 0 0010.607 10.607z" />
        </svg>
        <input
          v-model="searchQuery"
          type="search"
          placeholder="ค้นหาชื่อ หรือ รหัสพนักงาน..."
          class="w-full pl-11 pr-4 py-3 bg-surface border border-border rounded-xl text-foreground placeholder:text-foreground/30 focus:border-primary outline-none transition-colors min-h-[48px]"
        />
      </div>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="space-y-2">
      <div v-for="i in 5" :key="i" class="bg-surface rounded-xl border border-border p-4 animate-pulse flex gap-4">
        <div class="flex-1 space-y-2">
          <div class="h-5 bg-muted rounded w-48"></div>
          <div class="h-4 bg-muted rounded w-32"></div>
        </div>
        <div class="h-8 w-20 bg-muted rounded-lg"></div>
      </div>
    </div>

    <!-- Table -->
    <div v-else class="bg-surface rounded-xl border border-border overflow-hidden">
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="border-b border-border bg-muted/30">
              <th class="text-left px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider">ชื่อ-นามสกุล</th>
              <th class="text-left px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider">รหัสพนักงาน</th>
              <th class="text-left px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider">ตำแหน่ง</th>
              <th class="text-left px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider">แผนก</th>
              <th class="text-right px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider w-48">จัดการ</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="p in filtered"
              :key="p.id"
              class="border-b border-border/50 hover:bg-muted/20 transition-colors"
            >
              <td class="px-5 py-4 font-medium text-foreground">{{ p.full_name }}</td>
              <td class="px-5 py-4 text-foreground/60 font-mono text-xs">
                <div>{{ p.employee_id }}</div>
                <div class="mt-1 font-sans">
                  <span v-if="p.password_must_change" class="inline-flex px-2 py-0.5 rounded-full bg-warning-light text-warning text-[10px] font-semibold">รอเปลี่ยนรหัส</span>
                  <span v-else-if="p.password_enabled" class="inline-flex px-2 py-0.5 rounded-full bg-primary-light text-primary text-[10px] font-semibold">มีรหัสผ่าน</span>
                </div>
              </td>
              <td class="px-5 py-4 text-foreground/60">{{ p.position || '-' }}</td>
              <td class="px-5 py-4 text-foreground/60">{{ p.department || '-' }}</td>
              <td class="px-5 py-4 text-right">
                <div class="flex justify-end gap-2 flex-wrap">
                  <button @click="openTempPassword(p)" class="px-3 py-2 bg-muted text-foreground/70 rounded-lg text-xs font-semibold hover:bg-foreground hover:text-background transition-colors min-h-[36px] flex items-center gap-1">
                    ตั้งรหัส
                  </button>
                  <button @click="openEdit(p)" class="px-3 py-2 bg-primary-light text-primary rounded-lg text-xs font-semibold hover:bg-primary hover:text-white transition-colors min-h-[36px] flex items-center gap-1">
                    <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M16.862 4.487l1.687-1.688a1.875 1.875 0 112.652 2.652L10.582 16.07a4.5 4.5 0 01-1.897 1.13L6 18l.8-2.685a4.5 4.5 0 011.13-1.897l8.932-8.931zm0 0L19.5 7.125M18 14v4.75A2.25 2.25 0 0115.75 21H5.25A2.25 2.25 0 013 18.75V8.25A2.25 2.25 0 015.25 6H10" />
                    </svg>
                    แก้ไข
                  </button>
                  <button @click="remove(p)" class="px-3 py-2 bg-danger-light text-danger rounded-lg text-xs font-semibold hover:bg-danger hover:text-white transition-colors min-h-[36px] flex items-center gap-1">
                    <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M14.74 9l-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 01-2.244 2.077H8.084a2.25 2.25 0 01-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 00-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 013.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 00-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 00-7.5 0" />
                    </svg>
                    ลบ
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="filtered.length === 0" class="p-8 text-center text-foreground/40 text-sm">
        ไม่พบข้อมูลพนักงาน
      </div>
    </div>

    <!-- Temporary Password Modal -->
    <div v-if="tempItem" class="fixed inset-0 z-50 flex items-center justify-center bg-foreground/30 backdrop-blur-sm p-4" @click.self="closeTempPassword">
      <div class="bg-surface rounded-2xl border border-border shadow-xl w-full max-w-md p-6">
        <div class="flex items-start justify-between gap-4 mb-5">
          <div>
            <h2 class="text-lg font-bold text-foreground">ตั้งรหัสผ่านชั่วคราว</h2>
            <p class="text-sm text-foreground/50 mt-1">{{ tempItem.full_name }} · {{ tempItem.employee_id }}</p>
          </div>
          <button @click="closeTempPassword" class="p-2 hover:bg-muted rounded-lg min-h-[44px] min-w-[44px]">✕</button>
        </div>
        <form @submit.prevent="setTemporaryPassword" class="space-y-4">
          <div class="rounded-xl bg-warning-light/50 border border-warning/20 px-4 py-3 text-xs text-foreground/65">
            พนักงานจะถูกออกจาก session เดิม และต้องเปลี่ยนรหัสนี้ทันทีหลัง login ครั้งแรก
          </div>
          <div>
            <label class="block text-xs font-semibold text-foreground/60 mb-1.5">Temporary password</label>
            <input v-model="tempPassword" type="password" autocomplete="new-password" minlength="12" required class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px]" />
            <p class="text-xs text-foreground/40 mt-1">อย่างน้อย 12 ตัว มี A-Z, a-z และตัวเลข</p>
          </div>
          <div>
            <label class="block text-xs font-semibold text-foreground/60 mb-1.5">ยืนยัน Temporary password</label>
            <input v-model="tempPasswordConfirm" type="password" autocomplete="new-password" minlength="12" required class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px]" />
          </div>
          <div class="flex gap-3 pt-2">
            <button type="button" @click="closeTempPassword" class="flex-1 py-3 border border-border rounded-xl text-sm font-semibold text-foreground/70 hover:bg-muted min-h-[48px]">ยกเลิก</button>
            <button type="submit" :disabled="tempSaving" class="flex-1 py-3 bg-primary hover:bg-primary-dark disabled:bg-foreground/10 text-white rounded-xl text-sm font-semibold min-h-[48px]">
              {{ tempSaving ? 'กำลังตั้งรหัส...' : 'ตั้งรหัสชั่วคราว' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- Edit Modal -->
    <div v-if="editItem" class="fixed inset-0 z-50 flex items-center justify-center bg-foreground/30 backdrop-blur-sm p-4" @click.self="editItem = null">
      <div class="bg-surface rounded-2xl border border-border shadow-xl w-full max-w-lg max-h-[90vh] overflow-auto p-6">
        <div class="flex items-center justify-between mb-6">
          <h2 class="text-lg font-bold text-foreground">แก้ไขข้อมูลพนักงาน</h2>
          <button @click="editItem = null" class="p-2 hover:bg-muted rounded-lg transition-colors min-h-[44px] min-w-[44px] flex items-center justify-center">
            <svg class="w-5 h-5 text-foreground/50" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        <form @submit.prevent="saveEdit" class="space-y-4">
          <div>
            <label class="block text-xs font-semibold text-foreground/60 mb-1.5">ชื่อ-นามสกุล *</label>
            <input v-model="editForm.full_name" required class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px]" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-foreground/60 mb-1.5">ตำแหน่ง</label>
              <input v-model="editForm.position" class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px]" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-foreground/60 mb-1.5">แผนก</label>
              <input v-model="editForm.department" class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px]" />
            </div>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-foreground/60 mb-1.5">เบอร์โทร</label>
              <input v-model="editForm.phone_number" inputmode="tel" class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px]" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-foreground/60 mb-1.5">สิทธิ์ระบบ</label>
              <select v-model="editForm.role" class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px] bg-surface">
                <option value="employee">Employee</option>
                <option value="admin">Admin</option>
                <option value="auditor">Auditor — ดู Audit Log เท่านั้น</option>
              </select>
            </div>
          </div>
          <div class="flex gap-3 pt-2">
            <button type="button" @click="editItem = null" class="flex-1 py-3 border border-border rounded-xl text-sm font-semibold text-foreground/70 hover:bg-muted transition-colors min-h-[48px]">ยกเลิก</button>
            <button type="submit" :disabled="saving" class="flex-1 py-3 bg-primary hover:bg-primary-dark disabled:bg-foreground/10 text-white rounded-xl text-sm font-semibold transition-colors min-h-[48px]">
              {{ saving ? 'กำลังบันทึก...' : 'บันทึก' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import api from '../api'

const loading = ref(true)
const saving = ref(false)
const list = ref([])
const searchQuery = ref('')
const editItem = ref(null)
const tempItem = ref(null)
const tempPassword = ref('')
const tempPasswordConfirm = ref('')
const tempSaving = ref(false)
const editForm = reactive({
  full_name: '', position: '', department: '', phone_number: '', role: 'employee',
})

const filtered = computed(() => {
  const q = searchQuery.value.toLowerCase()
  if (!q) return list.value
  return list.value.filter(p =>
    p.full_name.toLowerCase().includes(q) || p.employee_id.toLowerCase().includes(q)
  )
})

onMounted(async () => {
  try {
    const res = await api.get('/admin/personnel', { params: { limit: 100 } })
    list.value = res.data.items
  } finally {
    loading.value = false
  }
})

function openTempPassword(p) {
  tempItem.value = p
  tempPassword.value = ''
  tempPasswordConfirm.value = ''
}

function closeTempPassword() {
  tempItem.value = null
  tempPassword.value = ''
  tempPasswordConfirm.value = ''
}

async function setTemporaryPassword() {
  if (tempPassword.value !== tempPasswordConfirm.value) {
    alert('รหัสผ่านทั้งสองช่องไม่ตรงกัน')
    return
  }
  tempSaving.value = true
  try {
    await api.post(`/admin/personnel/${tempItem.value.id}/temporary-password`, {
      temporary_password: tempPassword.value,
    })
    tempItem.value.password_enabled = true
    tempItem.value.password_must_change = true
    closeTempPassword()
    alert('ตั้งรหัสผ่านชั่วคราวแล้ว')
  } catch (err) {
    alert(err.response?.data?.detail || 'ไม่สามารถตั้งรหัสผ่านชั่วคราวได้')
  } finally {
    tempSaving.value = false
  }
}

function openEdit(p) {
  editItem.value = p
  Object.assign(editForm, {
    full_name: p.full_name,
    position: p.position || '',
    department: p.department || '',
    phone_number: p.phone_number || '',
    role: p.role || 'employee',
  })
}

async function saveEdit() {
  saving.value = true
  try {
    const res = await api.put(`/admin/personnel/${editItem.value.id}`, editForm)
    Object.assign(editItem.value, res.data)
    editItem.value = null
  } catch (err) {
    alert(err.response?.data?.detail || 'เกิดข้อผิดพลาด')
  } finally {
    saving.value = false
  }
}

async function remove(p) {
  if (!confirm(`ต้องการลบ ${p.full_name} ?`)) return
  try {
    await api.delete(`/admin/personnel/${p.id}`)
    list.value = list.value.filter(i => i.id !== p.id)
  } catch (err) {
    alert(err.response?.data?.detail || 'เกิดข้อผิดพลาด')
  }
}
</script>
