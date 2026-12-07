<template>
  <div class="page-container">
    <el-row :gutter="20" style="margin-bottom:20px">
      <el-col :span="6" v-for="card in dashCards" :key="card.key">
        <el-card shadow="hover">
          <div class="dash-card">
            <div class="dash-label">{{ card.label }}</div>
            <div class="dash-value" :style="{ color: card.color }">{{ dashboard[card.key] || 0 }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card>
      <template #header><span>用户管理</span></template>
      <el-table :data="users" stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="username" label="用户名" width="140" />
        <el-table-column prop="email" label="邮箱" min-width="180" />
        <el-table-column label="角色" width="120">
          <template #default="{ row }">
            <el-tag :type="row.role === 'admin' ? 'danger' : ''" size="small">{{ row.role === 'admin' ? '管理员' : '用户' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-switch :model-value="row.is_active" @change="(v) => toggleActive(row, v)" />
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="注册时间" width="170" />
        <el-table-column prop="last_login_at" label="最后登录" width="170" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="toggleRole(row)" :disabled="row.id === currentUser.id">
              {{ row.role === 'admin' ? '降为用户' : '升为管理员' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card style="margin-top:20px">
      <template #header><span>操作日志</span></template>
      <el-table :data="logs" stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="username" label="用户" width="120" />
        <el-table-column prop="action" label="操作" width="120" />
        <el-table-column prop="resource" label="对象" width="140" />
        <el-table-column prop="ip" label="IP" width="140" />
        <el-table-column label="结果" width="80">
          <template #default="{ row }">
            <el-tag :type="row.success ? 'success' : 'danger'" size="small">{{ row.success ? '成功' : '失败' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="detail" label="详情" min-width="200" show-overflow-tooltip />
        <el-table-column prop="created_at" label="时间" width="170" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/store/user'
import { systemApi, historyApi } from '@/api/modules'

const userStore = useUserStore()
const currentUser = computed(() => userStore.user || {})
const dashboard = ref({})
const users = ref([])
const logs = ref([])

const dashCards = [
  { key: 'users', label: '用户总数', color: '#409eff' },
  { key: 'projects', label: '项目总数', color: '#67c23a' },
  { key: 'generations', label: '生成记录', color: '#e6a23c' },
  { key: 'tests', label: '测试记录', color: '#f56c6c' },
]

async function loadAll() {
  const [d, u, l] = await Promise.all([
    systemApi.dashboard(),
    systemApi.users(),
    historyApi.operations({ page: 1, page_size: 50 }),
  ])
  dashboard.value = d.data
  users.value = u.data
  logs.value = l.data.items
}

async function toggleRole(row) {
  const newRole = row.role === 'admin' ? 'user' : 'admin'
  try {
    await ElMessageBox.confirm(`确定将「${row.username}」的角色改为「${newRole === 'admin' ? '管理员' : '普通用户'}」？`, '提示', { type: 'warning' })
    await systemApi.updateRole(row.id, newRole)
    ElMessage.success('角色已更新')
    loadAll()
  } catch (e) {}
}

async function toggleActive(row, val) {
  try {
    await systemApi.toggleActive(row.id, val)
    ElMessage.success(val ? '已启用' : '已禁用')
    loadAll()
  } catch (e) {}
}

onMounted(loadAll)
</script>

<style scoped>
.dash-card { text-align: center; padding: 8px 0; }
.dash-label { font-size: 13px; color: #909399; }
.dash-value { font-size: 28px; font-weight: 600; margin-top: 8px; }
</style>
