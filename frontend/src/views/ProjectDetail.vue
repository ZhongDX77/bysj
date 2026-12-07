<template>
  <div class="page-container">
    <el-page-header @back="$router.push('/projects')" :content="project.name || '项目详情'" style="margin-bottom: 16px" />

    <el-card style="margin-bottom: 16px">
      <el-descriptions :column="3" border>
        <el-descriptions-item label="项目名称">{{ project.name }}</el-descriptions-item>
        <el-descriptions-item label="输入方式">{{ inputTypeMap[project.input_type] }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusType(project.status)" size="small">{{ statusMap[project.status] }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ project.created_at }}</el-descriptions-item>
        <el-descriptions-item label="项目描述" :span="2">{{ project.description || '-' }}</el-descriptions-item>
        <el-descriptions-item label="项目描述详情" :span="3">
          {{ project.project_description || '-' }}
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-tabs v-model="activeTab" type="border-card">
      <!-- 技术栈解析 -->
      <el-tab-pane label="技术栈解析" name="parse">
        <div style="margin-bottom: 12px">
          <el-button type="primary" :loading="parsing" @click="doParse">
            <el-icon><Search /></el-icon> {{ project.tech_stack ? '重新解析' : '开始解析' }}
          </el-button>
        </div>
        <template v-if="project.tech_stack">
          <el-descriptions title="解析结果" :column="2" border>
            <el-descriptions-item label="主语言">
              <el-tag type="success">{{ project.tech_stack.language || '-' }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="语言版本">{{ project.tech_stack.language_version || '-' }}</el-descriptions-item>
            <el-descriptions-item label="框架">{{ project.tech_stack.framework || '-' }}</el-descriptions-item>
            <el-descriptions-item label="包管理器">{{ project.tech_stack.package_manager || '-' }}</el-descriptions-item>
            <el-descriptions-item label="运行时">{{ project.tech_stack.runtime || '-' }}</el-descriptions-item>
            <el-descriptions-item label="构建工具">{{ project.tech_stack.build_tool || '-' }}</el-descriptions-item>
            <el-descriptions-item label="启动入口">{{ project.tech_stack.entrypoint || '-' }}</el-descriptions-item>
            <el-descriptions-item label="监听端口">{{ project.tech_stack.port || '-' }}</el-descriptions-item>
            <el-descriptions-item label="关键依赖" :span="2">
              <el-tag v-for="d in (project.tech_stack.dependencies || [])" :key="d" size="small" style="margin: 2px">{{ d }}</el-tag>
              <span v-if="!(project.tech_stack.dependencies || []).length">-</span>
            </el-descriptions-item>
            <el-descriptions-item label="依赖服务" :span="2">
              <el-tag v-for="s in (project.tech_stack.services || [])" :key="s" size="small" type="warning" style="margin: 2px">{{ s }}</el-tag>
              <span v-if="!(project.tech_stack.services || []).length">-</span>
            </el-descriptions-item>
            <el-descriptions-item label="备注" :span="2">{{ project.tech_stack.notes || '-' }}</el-descriptions-item>
          </el-descriptions>
        </template>
        <el-empty v-else description="尚未解析，请点击「开始解析」" />
      </el-tab-pane>

      <!-- Dockerfile 生成 -->
      <el-tab-pane label="Dockerfile 生成" name="dockerfile">
        <el-form :inline="true" style="margin-bottom: 12px">
          <el-form-item label="基础镜像偏好">
            <el-select v-model="dockerfileOpts.base_image_preference" placeholder="自动选择" clearable style="width:160px">
              <el-option label="自动（推荐）" value="" />
              <el-option label="alpine（最小）" value="alpine" />
              <el-option label="slim（精简）" value="slim" />
              <el-option label="distroless（安全）" value="distroless" />
              <el-option label="完整版" value="full" />
            </el-select>
          </el-form-item>
          <el-form-item label="暴露端口">
            <el-input-number v-model="dockerfileOpts.expose_port" :min="1" :max="65535" placeholder="自动" />
          </el-form-item>
          <el-form-item label="额外要求">
            <el-input v-model="dockerfileOpts.extra_instructions" placeholder="如：启用多阶段构建" style="width:220px" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="genLoading.dockerfile" @click="genDockerfile">
              <el-icon><MagicStick /></el-icon> 生成 Dockerfile
            </el-button>
          </el-form-item>
        </el-form>

        <template v-if="latestDockerfile">
          <el-alert v-if="latestDockerfile.extra?.notes?.length" type="info" :closable="false" style="margin-bottom:12px">
            <div v-for="(n, i) in latestDockerfile.extra.notes" :key="i">• {{ n }}</div>
          </el-alert>
          <CodeViewer :code="latestDockerfile.dockerfile_content" filename="Dockerfile" />
          <div style="margin-top:12px; display:flex; gap:8px">
            <el-tag size="small">基础镜像: {{ latestDockerfile.extra?.base_image || '-' }}</el-tag>
            <el-tag size="small" type="success">端口: {{ latestDockerfile.extra?.expose_port || '-' }}</el-tag>
            <el-tag size="small" type="warning">耗时: {{ latestDockerfile.latency_ms }}ms</el-tag>
            <el-tag size="small" type="info">Token: {{ latestDockerfile.tokens_used }}</el-tag>
          </div>
        </template>
        <el-empty v-else description="尚未生成 Dockerfile" />
      </el-tab-pane>

      <!-- Compose 生成 -->
      <el-tab-pane label="Compose 编排" name="compose">
        <el-form :inline="true" style="margin-bottom: 12px">
          <el-form-item label="附加服务">
            <el-select v-model="composeOpts.services" multiple placeholder="选择依赖服务" style="width:280px">
              <el-option v-for="s in serviceOptions" :key="s" :label="s" :value="s" />
            </el-select>
          </el-form-item>
          <el-form-item label="额外要求">
            <el-input v-model="composeOpts.extra_instructions" placeholder="可选" style="width:220px" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="genLoading.compose" @click="genCompose" :disabled="!latestDockerfile">
              <el-icon><MagicStick /></el-icon> 生成 Compose
            </el-button>
          </el-form-item>
        </el-form>
        <el-alert v-if="!latestDockerfile" type="warning" :closable="false" title="请先生成 Dockerfile，Compose 将基于其构建主服务" style="margin-bottom:12px" />
        <template v-if="latestCompose">
          <CodeViewer :code="latestCompose.compose_content" filename="docker-compose.yml" />
          <div style="margin-top:12px; display:flex; gap:8px; flex-wrap:wrap">
            <el-tag v-for="s in (latestCompose.extra?.services || [])" :key="s" size="small">{{ s }}</el-tag>
            <el-tag size="small" type="warning">耗时: {{ latestCompose.latency_ms }}ms</el-tag>
          </div>
        </template>
        <el-empty v-else description="尚未生成 docker-compose.yml" />
      </el-tab-pane>

      <!-- 优化建议 -->
      <el-tab-pane label="优化建议" name="optimize">
        <div style="margin-bottom: 12px">
          <el-button type="primary" :loading="optimizing" @click="doOptimize" :disabled="!latestDockerfile && !latestCompose">
            <el-icon><Cpu /></el-icon> 分析优化建议
          </el-button>
        </div>
        <template v-if="optimizeResult">
          <el-card style="margin-bottom:12px">
            <div style="display:flex; align-items:center; gap:20px">
              <el-progress type="dashboard" :percentage="optimizeResult.score || 0" :color="scoreColor" :width="100" />
              <div>
                <div style="font-size:14px;color:#606266">优化评分</div>
                <div style="margin-top:4px;color:#909399">{{ optimizeResult.summary }}</div>
              </div>
            </div>
          </el-card>
          <el-collapse v-model="activeSuggestions">
            <el-collapse-item v-for="(s, i) in optimizeResult.suggestions" :key="i" :name="i">
              <template #title>
                <el-tag :type="severityType(s.severity)" size="small" style="margin-right:8px">{{ s.category }}</el-tag>
                <span>{{ s.title }}</span>
              </template>
              <p style="color:#606266">{{ s.description }}</p>
              <div v-if="s.before_snippet" style="margin-top:8px">
                <div style="font-size:12px;color:#f56c6c;margin-bottom:4px">修改前：</div>
                <pre class="code-block light">{{ s.before_snippet }}</pre>
              </div>
              <div v-if="s.after_snippet" style="margin-top:8px">
                <div style="font-size:12px;color:#67c23a;margin-bottom:4px">建议修改为：</div>
                <pre class="code-block light">{{ s.after_snippet }}</pre>
              </div>
            </el-collapse-item>
          </el-collapse>
        </template>
        <el-empty v-else description="尚未进行优化分析" />
      </el-tab-pane>

      <!-- Docker 执行 -->
      <el-tab-pane label="Docker 执行测试" name="execute">
        <el-alert v-if="!latestDockerfile" type="info" :closable="false" title="请先生成 Dockerfile" style="margin-bottom:12px" />
        <template v-else>
          <el-form :inline="true" style="margin-bottom: 12px">
            <el-form-item>
              <el-button @click="doLint" :loading="execLoading.lint">
                <el-icon><DocumentChecked /></el-icon> 语法检查
              </el-button>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="doBuild" :loading="execLoading.build">
                <el-icon><Cpu /></el-icon> 构建镜像
              </el-button>
            </el-form-item>
            <el-form-item label="镜像标签">
              <el-input v-model="execOpts.image_tag" placeholder="留空自动生成" style="width:280px" />
            </el-form-item>
            <el-form-item label="运行命令">
              <el-input v-model="execOpts.run_command" placeholder="留空使用默认" style="width:220px" />
            </el-form-item>
            <el-form-item>
              <el-button type="success" @click="doRun" :loading="execLoading.run">
                <el-icon><VideoPlay /></el-icon> 运行容器
              </el-button>
            </el-form-item>
          </el-form>

          <el-card v-if="lintResult" style="margin-bottom:12px">
            <template #header><span>语法检查结果</span></template>
            <el-tag :type="lintResult.valid ? 'success' : 'danger'">{{ lintResult.valid ? '通过' : '存在问题' }}</el-tag>
            <ul v-if="lintResult.issues?.length" style="margin-top:8px; color:#606266">
              <li v-for="(iss, i) in lintResult.issues" :key="i">{{ iss }}</li>
            </ul>
          </el-card>

          <el-card v-if="buildLog" style="margin-bottom:12px">
            <template #header>
              <div class="card-header">
                <span>构建日志</span>
                <div>
                  <el-tag :type="execStatusType(buildLog.status)" size="small">{{ buildLog.status }}</el-tag>
                  <el-tag v-if="buildLog.duration_ms" size="small" style="margin-left:4px">{{ buildLog.duration_ms }}ms</el-tag>
                </div>
              </div>
            </template>
            <pre class="code-block">{{ buildLog.log_output || buildLog.error_message || '(无输出)' }}</pre>
          </el-card>

          <el-card v-if="runLog">
            <template #header>
              <div class="card-header">
                <span>运行日志</span>
                <div>
                  <el-tag :type="execStatusType(runLog.status)" size="small">{{ runLog.status }}</el-tag>
                  <el-tag v-if="runLog.exit_code !== null" size="small" style="margin-left:4px">退出码: {{ runLog.exit_code }}</el-tag>
                  <el-tag v-if="runLog.duration_ms" size="small" style="margin-left:4px">{{ runLog.duration_ms }}ms</el-tag>
                </div>
              </div>
            </template>
            <pre class="code-block">{{ runLog.log_output || runLog.error_message || '(无输出)' }}</pre>
          </el-card>
        </template>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import CodeViewer from '@/components/CodeViewer.vue'
import { projectApi } from '@/api/project'
import { parseApi, generateApi, executeApi } from '@/api/modules'

const route = useRoute()
const projectId = route.params.id
const activeTab = ref('parse')

const project = ref({})
const generations = ref([])

const inputTypeMap = { manual: '手动描述', files: '文件上传', repo: 'Git仓库' }
const statusMap = { pending: '待解析', parsed: '已解析', generating: '生成中', generated: '已生成', failed: '失败' }
const statusType = (s) => ({ pending: 'info', parsed: '', generated: 'success', failed: 'danger', generating: 'warning' }[s] || 'info')
const severityType = (s) => ({ info: 'info', warning: 'warning', critical: 'danger' }[s] || 'info')
const execStatusType = (s) => ({ success: 'success', failed: 'danger', running: 'warning', timeout: 'warning', pending: 'info' }[s] || 'info')

const serviceOptions = ['mysql', 'redis', 'mongodb', 'postgres', 'nginx', 'rabbitmq', 'elasticsearch']

const latestDockerfile = computed(() => generations.value.filter(g => g.gen_type === 'dockerfile' && g.success === 'success').at(-1))
const latestCompose = computed(() => generations.value.filter(g => g.gen_type === 'compose' && g.success === 'success').at(-1))

const parsing = ref(false)
const genLoading = reactive({ dockerfile: false, compose: false })
const optimizing = ref(false)
const execLoading = reactive({ lint: false, build: false, run: false })

const dockerfileOpts = reactive({ base_image_preference: '', expose_port: null, extra_instructions: '' })
const composeOpts = reactive({ services: [], extra_instructions: '' })
const execOpts = reactive({ image_tag: '', run_command: '' })

const optimizeResult = ref(null)
const activeSuggestions = ref([])
const lintResult = ref(null)
const buildLog = ref(null)
const runLog = ref(null)

const scoreColor = computed(() => {
  const s = optimizeResult.value?.score || 0
  if (s >= 80) return '#67c23a'
  if (s >= 60) return '#e6a23c'
  return '#f56c6c'
})

async function loadProject() {
  const res = await projectApi.get(projectId)
  project.value = res.data
  // 加载生成历史
  try {
    const genRes = await generateApi.getGeneration ? null : null
  } catch (e) {}
  // 通过 history 接口加载
  const { historyApi } = await import('@/api/modules')
  const histRes = await historyApi.generations({ project_id: projectId, page_size: 50 })
  generations.value = histRes.data.items
}

async function doParse() {
  parsing.value = true
  try {
    const res = await parseApi.parse({ project_id: projectId })
    ElMessage.success('技术栈解析完成')
    project.value.tech_stack = res.data.tech_stack
    project.value.status = 'parsed'
  } finally {
    parsing.value = false
  }
}

async function genDockerfile() {
  genLoading.dockerfile = true
  try {
    const res = await generateApi.dockerfile({
      project_id: projectId,
      base_image_preference: dockerfileOpts.base_image_preference || null,
      expose_port: dockerfileOpts.expose_port || null,
      extra_instructions: dockerfileOpts.extra_instructions || null,
    })
    ElMessage.success('Dockerfile 生成成功')
    generations.value.push(res.data)
    project.value.status = 'generated'
  } finally {
    genLoading.dockerfile = false
  }
}

async function genCompose() {
  genLoading.compose = true
  try {
    const res = await generateApi.compose({
      project_id: projectId,
      services: composeOpts.services,
      extra_instructions: composeOpts.extra_instructions || null,
    })
    ElMessage.success('Compose 生成成功')
    generations.value.push(res.data)
  } finally {
    genLoading.compose = false
  }
}

async function doOptimize() {
  optimizing.value = true
  try {
    const targetGen = latestDockerfile.value || latestCompose.value
    const res = await generateApi.optimize({
      generation_id: targetGen.id,
      dockerfile: latestDockerfile.value?.dockerfile_content,
      compose: latestCompose.value?.compose_content,
      tech_stack: project.value.tech_stack,
    })
    optimizeResult.value = res.data
    activeSuggestions.value = (res.data.suggestions || []).map((_, i) => i)
    ElMessage.success('优化分析完成')
  } finally {
    optimizing.value = false
  }
}

async function doLint() {
  execLoading.lint = true
  try {
    const res = await executeApi.lint(latestDockerfile.value.id)
    lintResult.value = res.data
  } finally {
    execLoading.lint = false
  }
}

async function doBuild() {
  execLoading.build = true
  buildLog.value = null
  try {
    const res = await executeApi.build({
      generation_id: latestDockerfile.value.id,
      image_tag: execOpts.image_tag || null,
      test_type: 'build',
    })
    buildLog.value = res.data
    if (res.data.status === 'success') {
      ElMessage.success('镜像构建成功')
      if (!execOpts.image_tag) execOpts.image_tag = res.data.image_tag
    } else {
      ElMessage.error('镜像构建失败，请查看日志')
    }
  } finally {
    execLoading.build = false
  }
}

async function doRun() {
  execLoading.run = true
  runLog.value = null
  try {
    const res = await executeApi.run({
      generation_id: latestDockerfile.value.id,
      image_tag: execOpts.image_tag || null,
      run_command: execOpts.run_command || null,
      test_type: 'run',
    })
    runLog.value = res.data
    if (res.data.status === 'success') ElMessage.success('容器运行成功')
    else ElMessage.warning('容器运行结束：' + res.data.status)
  } finally {
    execLoading.run = false
  }
}

onMounted(loadProject)
</script>
