<template>
  <el-container class="layout-container">
    <el-aside :width="isCollapse ? '64px' : '220px'" class="aside">
      <div class="logo">
        <img src="/docker.svg" alt="logo" />
        <span v-show="!isCollapse" class="logo-text">Dockerfile 生成系统</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapse"
        :collapse-transition="false"
        router
        background-color="#001529"
        text-color="#b7bdc7"
        active-text-color="#409eff"
      >
        <template v-for="item in menuItems" :key="item.path">
          <el-menu-item :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <template #title>{{ item.title }}</template>
          </el-menu-item>
        </template>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="isCollapse = !isCollapse">
            <Fold v-if="!isCollapse" />
            <Expand v-else />
          </el-icon>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item>{{ currentTitle }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <el-tooltip content="系统状态" placement="bottom">
            <el-icon class="status-icon" :class="statusClass" @click="checkStatus">
              <CircleCheck v-if="systemOk" />
              <Warning v-else />
            </el-icon>
          </el-tooltip>
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="30" style="background:#409eff">{{ username.charAt(0).toUpperCase() }}</el-avatar>
              <span class="username">{{ username }}</span>
              <el-tag v-if="isAdmin" size="small" type="danger">管理员</el-tag>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人中心</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="main">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/store/user'
import { systemApi } from '@/api/modules'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const isCollapse = ref(false)
const systemOk = ref(true)

const menuItems = computed(() => {
  const items = [
    { path: '/dashboard', title: '工作台', icon: 'Odometer' },
    { path: '/projects', title: '项目管理', icon: 'Folder' },
    { path: '/generate', title: '快速生成', icon: 'MagicStick' },
    { path: '/history', title: '生成历史', icon: 'Clock' },
    { path: '/tests', title: '测试记录', icon: 'Monitor' },
    { path: '/profile', title: '个人中心', icon: 'User' },
  ]
  if (userStore.isAdmin) {
    items.push({ path: '/admin', title: '系统管理', icon: 'Setting' })
  }
  return items
})

const activeMenu = computed(() => {
  const path = route.path
  if (path.startsWith('/projects')) return '/projects'
  return path
})

const currentTitle = computed(() => route.meta.title || '')
const username = computed(() => userStore.username)
const isAdmin = computed(() => userStore.isAdmin)
const statusClass = computed(() => (systemOk.value ? 'ok' : 'err'))

async function checkStatus() {
  try {
    const res = await systemApi.status()
    const llmOk = res.data.llm?.available
    const dockerOk = res.data.docker?.available
    systemOk.value = llmOk
    ElMessageBox.alert(
      `LLM 服务：${llmOk ? '可用 (' + res.data.llm.model + ')' : '不可用 (' + (res.data.llm?.reason || '') + ')'}<br/>` +
      `Docker：${dockerOk ? '可用 (v' + res.data.docker.version + ')' : '不可用 (' + (res.data.docker?.reason || '') + ')'}`,
      '系统状态',
      { dangerouslyUseHTMLString: true }
    )
  } catch (e) {
    systemOk.value = false
  }
}

function handleCommand(cmd) {
  if (cmd === 'profile') router.push('/profile')
  else if (cmd === 'logout') {
    ElMessageBox.confirm('确定退出登录吗？', '提示', { type: 'warning' })
      .then(() => {
        userStore.logout()
        router.push('/login')
        ElMessage.success('已退出登录')
      })
      .catch(() => {})
  }
}

onMounted(async () => {
  if (userStore.isLoggedIn && !userStore.user) {
    await userStore.fetchMe()
  }
  try {
    const res = await systemApi.status()
    systemOk.value = res.data.llm?.available
  } catch (e) {
    systemOk.value = false
  }
})
</script>

<style scoped>
.layout-container {
  height: 100vh;
}
.aside {
  background-color: #001529;
  transition: width 0.28s;
  overflow: hidden;
}
.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: #fff;
}
.logo img {
  width: 32px;
  height: 32px;
}
.logo-text {
  font-size: 15px;
  font-weight: 600;
  white-space: nowrap;
}
:deep(.el-menu) {
  border-right: none;
}
.header {
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #e6e6e6;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
}
.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}
.collapse-btn {
  font-size: 20px;
  cursor: pointer;
  color: #5a5e66;
}
.header-right {
  display: flex;
  align-items: center;
  gap: 20px;
}
.status-icon {
  font-size: 20px;
  cursor: pointer;
}
.status-icon.ok { color: #67c23a; }
.status-icon.err { color: #f56c6c; }
.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
}
.username {
  font-size: 14px;
}
.main {
  background: #f5f7fa;
  padding: 20px;
  overflow-y: auto;
}
.fade-enter-active, .fade-leave-active {
  transition: opacity 0.2s;
}
.fade-enter-from, .fade-leave-to {
  opacity: 0;
}
</style>
