<template>
  <div>
    <div class="mb-8">
      <h1 class="text-2xl font-bold text-foreground">ประวัติภูมิคุ้มกัน</h1>
      <p class="text-sm text-foreground/50 mt-1">ค้นหา แก้ไข และลบประวัติผลตรวจภูมิคุ้มกัน</p>
    </div>

    <div class="mb-6">
      <div class="relative max-w-md">
        <svg class="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-foreground/30" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.5">
          <path stroke-linecap="round" stroke-linejoin="round" d="M21 21l-5.197-5.197m0 0A7.5 7.5 0 105.196 5.196a7.5 7.5 0 0010.607 10.607z" />
        </svg>
        <input v-model="searchQuery" type="search" placeholder="ค้นหาชื่อ หรือ รหัสพนักงาน..." class="w-full pl-11 pr-4 py-3 bg-surface border border-border rounded-xl text-foreground placeholder:text-foreground/30 focus:border-primary outline-none transition-colors min-h-[48px]" />
      </div>
    </div>

    <div v-if="loading" class="space-y-2">
      <div v-for="i in 5" :key="i" class="bg-surface rounded-xl border border-border p-4 animate-pulse flex gap-4">
        <div class="flex-1 space-y-2"><div class="h-5 bg-muted rounded w-48"></div><div class="h-4 bg-muted rounded w-32"></div></div>
        <div class="h-8 w-20 bg-muted rounded-lg"></div>
      </div>
    </div>

    <div v-else class="bg-surface rounded-xl border border-border overflow-hidden">
      <div class="overflow-x-auto">
        <table class="w-full text-sm">
          <thead>
            <tr class="border-b border-border bg-muted/30">
              <th class="text-left px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider">ชื่อ</th>
              <th class="text-left px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider">โรค</th>
              <th class="text-left px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider">วันที่ตรวจ</th>
              <th class="text-left px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider">ผลตรวจ</th>
              <th class="text-left px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider">ค่าผลลัพธ์</th>
              <th class="text-left px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider">สถานะ</th>
              <th class="text-right px-5 py-4 font-semibold text-foreground/70 text-xs uppercase tracking-wider w-48">จัดการ</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="i in filtered" :key="i.id" class="border-b border-border/50 hover:bg-muted/20 transition-colors">
              <td class="px-5 py-4 font-medium text-foreground">{{ i.employee_name }}</td>
              <td class="px-5 py-4 text-foreground/60">{{ i.disease_name }}</td>
              <td class="px-5 py-4 text-foreground/60 font-mono text-xs">{{ i.test_date }}</td>
              <td class="px-5 py-4">
                <span class="px-2.5 py-1 rounded-lg text-xs font-semibold"
                  :class="i.result_status === 'Immune' ? 'bg-success-light text-success' : i.result_status === 'Positive' ? 'bg-warning-light text-warning' : 'bg-muted text-foreground/60'"
                >{{ i.result_status }}</span>
              </td>
              <td class="px-5 py-4 text-foreground/60 text-xs font-mono">{{ i.result_value || '-' }}</td>
              <td class="px-5 py-4">
                <span class="px-2.5 py-1 rounded-lg text-xs font-semibold"
                  :class="i.is_verified ? 'bg-success-light text-success' : 'bg-warning-light text-warning'"
                >{{ i.is_verified ? 'ยืนยันแล้ว' : 'รอตรวจสอบ' }}</span>
              </td>
              <td class="px-5 py-4 text-right">
                <div class="flex justify-end gap-2">
                  <button @click="openEdit(i)" class="px-3 py-2 bg-primary-light text-primary rounded-lg text-xs font-semibold hover:bg-primary hover:text-white transition-colors min-h-[36px] flex items-center gap-1">
                    <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M16.862 4.487l1.687-1.688a1.875 1.875 0 112.652 2.652L10.582 16.07a4.5 4.5 0 01-1.897 1.13L6 18l.8-2.685a4.5 4.5 0 011.13-1.897l8.932-8.931zm0 0L19.5 7.125M18 14v4.75A2.25 2.25 0 0115.75 21H5.25A2.25 2.25 0 013 18.75V8.25A2.25 2.25 0 015.25 6H10" />
                    </svg>
                    แก้ไข
                  </button>
                  <button @click="remove(i)" class="px-3 py-2 bg-danger-light text-danger rounded-lg text-xs font-semibold hover:bg-danger hover:text-white transition-colors min-h-[36px] flex items-center gap-1">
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
      <div v-if="filtered.length === 0" class="p-8 text-center text-foreground/40 text-sm">ไม่พบข้อมูล</div>
    </div>

    <!-- Edit Modal -->
    <div v-if="editItem" class="fixed inset-0 z-50 flex items-center justify-center bg-foreground/30 backdrop-blur-sm p-4" @click.self="editItem = null">
      <div class="bg-surface rounded-2xl border border-border shadow-xl w-full max-w-lg p-6">
        <div class="flex items-center justify-between mb-6">
          <h2 class="text-lg font-bold text-foreground">แก้ไขประวัติภูมิคุ้มกัน</h2>
          <button @click="editItem = null" class="p-2 hover:bg-muted rounded-lg transition-colors min-h-[44px] min-w-[44px] flex items-center justify-center">
            <svg class="w-5 h-5 text-foreground/50" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
              <path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        <form @submit.prevent="saveEdit" class="space-y-4">
          <div>
            <label class="block text-xs font-semibold text-foreground/60 mb-1.5">ชื่อโรค *</label>
            <input v-model="editForm.disease_name" required class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px]" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-foreground/60 mb-1.5">วันที่ตรวจ *</label>
              <input v-model="editForm.test_date" type="date" required class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px]" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-foreground/60 mb-1.5">ผลตรวจ *</label>
              <select v-model="editForm.result_status" required class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px] bg-surface">
                <option value="">เลือก</option>
                <option>Positive</option>
                <option>Negative</option>
                <option>Immune</option>
              </select>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-foreground/60 mb-1.5">ค่าผลลัพธ์</label>
              <input v-model="editForm.result_value" class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px]" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-foreground/60 mb-1.5">สถานะ</label>
              <select v-model="editForm.is_verified" class="w-full px-3 py-2.5 border border-border rounded-lg text-sm text-foreground focus:border-primary outline-none min-h-[44px] bg-surface">
                <option :value="true">ยืนยันแล้ว</option>
                <option :value="false">รอตรวจสอบ</option>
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
const editForm = reactive({ disease_name: '', test_date: '', result_status: '', result_value: '', is_verified: false })

const filtered = computed(() => {
  const q = searchQuery.value.toLowerCase()
  if (!q) return list.value
  return list.value.filter(i => i.employee_name.toLowerCase().includes(q) || i.employee_id?.toLowerCase().includes(q))
})

onMounted(async () => {
  try {
    const res = await api.get('/admin/immunity-records', { params: { limit: 100 } })
    list.value = res.data.items
  } finally { loading.value = false }
})

function openEdit(i) {
  editItem.value = i
  Object.assign(editForm, { disease_name: i.disease_name, test_date: i.test_date, result_status: i.result_status, result_value: i.result_value || '', is_verified: i.is_verified })
}

async function saveEdit() {
  saving.value = true
  try {
    const res = await api.put(`/admin/immunity-records/${editItem.value.id}`, editForm)
    Object.assign(editItem.value, res.data)
    editItem.value = null
  } catch (err) { alert(err.response?.data?.detail || 'เกิดข้อผิดพลาด') }
  finally { saving.value = false }
}

async function remove(i) {
  if (!confirm(`ต้องการลบประวัติภูมิคุ้มกันนี้?`)) return
  try {
    await api.delete(`/admin/immunity-records/${i.id}`)
    list.value = list.value.filter(x => x.id !== i.id)
  } catch (err) { alert(err.response?.data?.detail || 'เกิดข้อผิดพลาด') }
}
</script>
