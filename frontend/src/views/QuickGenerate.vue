<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header"><span>快速生成 Dockerfile</span></div>
      </template>
      <el-steps :active="step" finish-status="success" style="margin-bottom: 24px">
        <el-step title="描述项目" />
        <el-step title="解析技术栈" />
        <el-step title="生成配置" />
      </el-steps>

      <!-- 步骤1：输入 -->
      <div v-show="step === 0">
        <el-form label-position="top">
          <el-form-item label="项目描述（请尽量详细描述技术栈、框架、依赖、端口等）">
            <el-input v-model="form.description" type="textarea" :rows="6"
              placeholder="示例：这是一个基于 Python 3.10 + FastAPI 的 RESTful API 服务，使用 requirements.txt 管理依赖（含 uvicorn、sqlalchemy、pymysql），监听 8000 端口，依赖 MySQL 数据库" />
          </el-form-item>
          <el-button type="primary" :loading="parsing" @click="doParse" :disabled="!form.description">
            <el-icon><Search /></el-icon> 解析技术栈
          </el-button>
        </el-form>
      </div>

      <!-- 步骤2：确认技术栈 -->
      <div v-show="step === 1">
        <el-descriptions title="识别到的技术栈" :column="2" border style="margin-bottom:16px">
          <el-descriptions-item label="主语言"><el-tag type="success">{{ techStack.language || '-' }}</el-tag></el-descriptions-item>
          <el-descriptions-item label="版本">{{ techStack.language_version || '-' }}</el-descriptions-item>
          <el-descriptions-item label="框架">{{ techStack.framework || '-' }}</el-descriptions-item>
          <el-descriptions-item label="包管理器">{{ techStack.package_manager || '-' }}</el-descriptions-item>
          <el-descriptions-item label="端口">{{ techStack.port || '-' }}</el-descriptions-item>
          <el-descriptions-item label="入口">{{ techStack.entrypoint || '-' }}</el-descriptions-item>
        </el-descriptions>
        <el-button @click="step = 0">返回修改</el-button>
        <el-button type="primary" :loading="generating" @click="doGenerate">
          <el-icon><MagicStick /></el-icon> 生成 Dockerfile
        </el-button>
      </div>

      <!-- 步骤3：结果 -->
      <div v-show="step === 2">
        <el-alert v-if="result?.notes?.length" type="info" :closable="false" style="margin-bottom:12px">
          <div v-for="(n, i) in result.notes" :key="i">• {{ n }}</div>
        </el-alert>
        <CodeViewer :code="result?.dockerfile || ''" filename="Dockerfile" />
        <div style="margin-top:12px">
          <el-button @click="reset">再生成一个</el-button>
          <el-button type="primary" @click="saveAsProject">保存为项目</el-button>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import CodeViewer from '@/components/CodeViewer.vue'
import { parseApi, generateApi } from '@/api/modules'
import { projectApi } from '@/api/project'

const router = useRouter()
const step = ref(0)
const form = reactive({ description: '' })
const techStack = ref({})
const result = ref(null)
const parsing = ref(false)
const generating = ref(false)

async function doParse() {
  parsing.value = true
  try {
    const res = await parseApi.parse({ project_description: form.description })
    techStack.value = res.data.tech_stack
    step.value = 1
    ElMessage.success('技术栈解析完成')
  } finally {
    parsing.value = false
  }
}

async function doGenerate() {
  generating.value = true
  try {
    // 后端生成需绑定项目，此处自动创建临时项目
    const projRes = await projectApi.create({
      name: `快速生成-${new Date().toLocaleString('zh-CN', { hour12: false })}`,
      input_type: 'manual',
      project_description: form.description,
    })
    const projectId = projRes.data.id
    // 写入解析结果到项目
    await parseApi.parse({ project_id: projectId, project_description: form.description })
    // 生成 Dockerfile
    const genRes = await generateApi.dockerfile({ project_id: projectId })
    result.value = {
      dockerfile: genRes.data.dockerfile_content,
      notes: genRes.data.extra?.notes || [],
      generation_id: genRes.data.id,
      project_id: projectId,
    }
    step.value = 2
    ElMessage.success('生成完成')
  } catch (e) {
    ElMessage.error('生成失败：' + (e.message || ''))
  } finally {
    generating.value = false
  }
}

async function saveAsProject() {
  if (result.value?.project_id) {
    ElMessage.success('已保存为项目，即将跳转')
    router.push(`/projects/${result.value.project_id}`)
  }
}

function reset() {
  step.value = 0
  form.description = ''
  techStack.value = {}
  result.value = null
}
</script>
