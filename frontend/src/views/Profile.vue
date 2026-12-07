<template>
  <div class="page-container">
    <el-row :gutter="20">
      <el-col :span="12">
        <el-card>
          <template #header><span>个人信息</span></template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="用户名">{{ user.username }}</el-descriptions-item>
            <el-descriptions-item label="角色">
              <el-tag :type="user.role === 'admin' ? 'danger' : ''" size="small">{{ user.role === 'admin' ? '管理员' : '普通用户' }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="邮箱">{{ user.email || '-' }}</el-descriptions-item>
            <el-descriptions-item label="注册时间">{{ user.created_at }}</el-descriptions-item>
            <el-descriptions-item label="最后登录">{{ user.last_login_at || '-' }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header><span>我的统计</span></template>
          <el-descriptions :column="2" border>
            <el-descriptions-item label="项目数">{{ stats.project_count || 0 }}</el-descriptions-item>
            <el-descriptions-item label="生成次数">{{ stats.generation_count || 0 }}</el-descriptions-item>
            <el-descriptions-item label="生成成功">{{ stats.generation_success || 0 }}</el-descriptions-item>
            <el-descriptions-item label="生成成功率">{{ stats.generation_success_rate || 0 }}%</el-descriptions-item>
            <el-descriptions-item label="测试次数">{{ stats.test_count || 0 }}</el-descriptions-item>
            <el-descriptions-item label="测试成功">{{ stats.test_success || 0 }}</el-descriptions-item>
            <el-descriptions-item label="测试成功率">{{ stats.test_success_rate || 0 }}%</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top:20px">
      <template #header><span>修改密码</span></template>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px" style="max-width:480px">
        <el-form-item label="原密码" prop="oldPassword">
          <el-input v-model="form.oldPassword" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码" prop="newPassword">
          <el-input v-model="form.newPassword" type="password" show-password />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm">
          <el-input v-model="form.confirm" type="password" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="submit">确认修改</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/store/user'
import { authApi } from '@/api/auth'
import { historyApi } from '@/api/modules'

const userStore = useUserStore()
const user = computed(() => userStore.user || {})
const stats = ref({})
const formRef = ref()
const loading = ref(false)

const form = reactive({ oldPassword: '', newPassword: '', confirm: '' })
const validateConfirm = (rule, value, cb) => {
  if (value !== form.newPassword) cb(new Error('两次密码不一致'))
  else cb()
}
const rules = {
  oldPassword: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  newPassword: [{ required: true, message: '请输入新密码', trigger: 'blur' }, { min: 6, message: '至少6位', trigger: 'blur' }],
  confirm: [{ required: true, message: '请确认密码', trigger: 'blur' }, { validator: validateConfirm, trigger: 'blur' }],
}

async function submit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    loading.value = true
    try {
      await authApi.changePassword(form.oldPassword, form.newPassword)
      ElMessage.success('密码修改成功，请重新登录')
      userStore.logout()
      location.href = '/login'
    } finally {
      loading.value = false
    }
  })
}

onMounted(async () => {
  await userStore.fetchMe()
  try {
    const res = await historyApi.stats()
    stats.value = res.data
  } catch (e) {}
})
</script>
