<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>项目管理</span>
          <div>
            <el-input v-model="keyword" placeholder="搜索项目名" style="width: 200px; margin-right: 8px" clearable @keyup.enter="loadList" />
            <el-button type="primary" @click="openCreate('manual')">
              <el-icon><Plus /></el-icon> 手动创建
            </el-button>
            <el-button @click="openCreate('files')">
              <el-icon><Upload /></el-icon> 上传项目
            </el-button>
          </div>
        </div>
      </template>

      <el-table v-loading="loading" :data="tableData" stripe>
        <el-table-column type="index" width="50" />
        <el-table-column prop="name" label="项目名称" min-width="140">
          <template #default="{ row }">
            <el-link type="primary" @click="$router.push(`/projects/${row.id}`)">{{ row.name }}</el-link>
          </template>
        </el-table-column>
        <el-table-column prop="input_type" label="输入方式" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ inputTypeMap[row.input_type] || row.input_type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="技术栈" min-width="180">
          <template #default="{ row }">
            <template v-if="row.tech_stack?.language">
              <el-tag size="small" type="success">{{ row.tech_stack.language }}</el-tag>
              <el-tag v-if="row.tech_stack.framework" size="small" type="warning" style="margin-left:4px">{{ row.tech_stack.framework }}</el-tag>
            </template>
            <span v-else style="color:#c0c4cc">未解析</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ statusMap[row.status] }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170" />
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="$router.push(`/projects/${row.id}`)">详情</el-button>
            <el-button size="small" type="success" @click="quickParse(row)">解析</el-button>
            <el-button size="small" type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        style="margin-top: 16px; justify-content: flex-end"
        @size-change="loadList"
        @current-change="loadList"
      />
    </el-card>

    <!-- 手动创建对话框 -->
    <el-dialog v-model="manualVisible" title="手动创建项目" width="560px">
      <el-form ref="manualFormRef" :model="manualForm" :rules="manualRules" label-width="90px">
        <el-form-item label="项目名称" prop="name">
          <el-input v-model="manualForm.name" placeholder="如：Python Flask Web 应用" />
        </el-form-item>
        <el-form-item label="项目描述" prop="project_description">
          <el-input v-model="manualForm.project_description" type="textarea" :rows="5"
            placeholder="描述项目的技术栈、入口、端口、依赖等，例如：这是一个基于 Python 3.10 + Flask 的 Web API，使用 requirements.txt 管理依赖，监听 5000 端口" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="manualVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="submitManual">创建</el-button>
      </template>
    </el-dialog>

    <!-- 上传对话框 -->
    <el-dialog v-model="uploadVisible" title="上传项目文件创建" width="560px">
      <el-form ref="uploadFormRef" :model="uploadForm" :rules="uploadRules" label-width="90px">
        <el-form-item label="项目名称" prop="name">
          <el-input v-model="uploadForm.name" placeholder="项目名称" />
        </el-form-item>
        <el-form-item label="补充描述">
          <el-input v-model="uploadForm.description" type="textarea" :rows="3"
            placeholder="可选：补充项目说明" />
        </el-form-item>
        <el-form-item label="项目文件" prop="files">
          <el-upload
            ref="uploadRef"
            drag
            multiple
            :auto-upload="false"
            :on-change="onFileChange"
            :file-list="fileList"
            accept=".py,.js,.ts,.java,.go,.rb,.php,.rs,.txt,.toml,.json,.xml,.gradle,.yml,.yaml,.lock"
          >
            <el-icon class="el-icon--upload"><upload-filled /></el-icon>
            <div class="el-upload__text">拖拽文件到此处，或<em>点击上传</em></div>
            <template #tip>
              <div class="el-upload__tip">上传 requirements.txt / package.json / pom.xml 等依赖清单与源码文件</div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="submitUpload">创建并上传</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { projectApi } from '@/api/project'
import { parseApi } from '@/api/modules'

const loading = ref(false)
const tableData = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const keyword = ref('')

const inputTypeMap = { manual: '手动描述', files: '文件上传', repo: 'Git仓库' }
const statusMap = { pending: '待解析', parsed: '已解析', generating: '生成中', generated: '已生成', failed: '失败' }
const statusType = (s) => ({ pending: 'info', parsed: '', generated: 'success', failed: 'danger', generating: 'warning' }[s] || 'info')

async function loadList() {
  loading.value = true
  try {
    const res = await projectApi.list({ page: page.value, page_size: pageSize.value, keyword: keyword.value })
    tableData.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

// 手动创建
const manualVisible = ref(false)
const creating = ref(false)
const manualFormRef = ref()
const manualForm = reactive({ name: '', project_description: '' })
const manualRules = {
  name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  project_description: [{ required: true, message: '请输入项目描述', trigger: 'blur' }],
}

function openCreate(type) {
  if (type === 'manual') {
    Object.assign(manualForm, { name: '', project_description: '' })
    manualVisible.value = true
  } else {
    Object.assign(uploadForm, { name: '', description: '' })
    fileList.value = []
    uploadVisible.value = true
  }
}

async function submitManual() {
  await manualFormRef.value.validate(async (valid) => {
    if (!valid) return
    creating.value = true
    try {
      await projectApi.create({ ...manualForm, input_type: 'manual' })
      ElMessage.success('创建成功')
      manualVisible.value = false
      loadList()
    } finally {
      creating.value = false
    }
  })
}

// 上传创建
const uploadVisible = ref(false)
const uploadFormRef = ref()
const uploadRef = ref()
const fileList = ref([])
const uploadForm = reactive({ name: '', description: '' })
const uploadRules = {
  name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
}

function onFileChange(file, files) {
  fileList.value = files
}

async function submitUpload() {
  await uploadFormRef.value.validate(async (valid) => {
    if (!valid) return
    if (fileList.value.length === 0) {
      ElMessage.warning('请至少上传一个文件')
      return
    }
    creating.value = true
    try {
      const fd = new FormData()
      fd.append('name', uploadForm.name)
      if (uploadForm.description) fd.append('description', uploadForm.description)
      if (uploadForm.description) fd.append('project_description', uploadForm.description)
      fileList.value.forEach((f) => fd.append('files', f.raw))
      await projectApi.upload(fd)
      ElMessage.success('上传成功')
      uploadVisible.value = false
      loadList()
    } finally {
      creating.value = false
    }
  })
}

async function quickParse(row) {
  try {
    await ElMessageBox.confirm(`确定对项目「${row.name}」进行技术栈解析？`, '提示', { type: 'info' })
    const loading = ElMessage.service({ message: '正在解析技术栈...', duration: 0 })
    try {
      await parseApi.parse({ project_id: row.id })
      ElMessage.success('解析成功')
      loadList()
    } finally {
      loading.close()
    }
  } catch (e) {
    /* cancelled */
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确定删除项目「${row.name}」？删除后不可恢复`, '警告', { type: 'warning' })
    await projectApi.delete(row.id)
    ElMessage.success('删除成功')
    loadList()
  } catch (e) {
    /* cancelled */
  }
}

loadList()
</script>
