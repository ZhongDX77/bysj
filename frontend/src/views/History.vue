<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>生成历史</span>
          <el-select v-model="filterProjectId" placeholder="按项目筛选" clearable style="width:220px" @change="loadList">
            <el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </div>
      </template>
      <el-table v-loading="loading" :data="tableData" stripe>
        <el-table-column type="index" width="50" />
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="gen_type" label="类型" width="110">
          <template #default="{ row }">
            <el-tag :type="row.gen_type === 'dockerfile' ? '' : 'success'" size="small">{{ row.gen_type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="project_id" label="项目ID" width="80" />
        <el-table-column prop="model_name" label="模型" width="140" />
        <el-table-column prop="prompt_version" label="提示词版本" width="100" />
        <el-table-column prop="success" label="结果" width="90">
          <template #default="{ row }">
            <el-tag :type="row.success === 'success' ? 'success' : 'danger'" size="small">{{ row.success }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="tokens_used" label="Token" width="90" />
        <el-table-column prop="latency_ms" label="耗时(ms)" width="100" />
        <el-table-column prop="created_at" label="生成时间" width="170" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewDetail(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination
        v-model:current-page="page" v-model:page-size="pageSize" :total="total"
        :page-sizes="[10, 20, 50]" layout="total, sizes, prev, pager, next"
        style="margin-top:16px; justify-content:flex-end"
        @size-change="loadList" @current-change="loadList"
      />
    </el-card>

    <el-dialog v-model="detailVisible" title="生成详情" width="780px">
      <template v-if="current">
        <el-descriptions :column="2" border style="margin-bottom:12px">
          <el-descriptions-item label="ID">{{ current.id }}</el-descriptions-item>
          <el-descriptions-item label="类型">{{ current.gen_type }}</el-descriptions-item>
          <el-descriptions-item label="模型">{{ current.model_name }}</el-descriptions-item>
          <el-descriptions-item label="耗时">{{ current.latency_ms }}ms</el-descriptions-item>
          <el-descriptions-item label="Token">{{ current.tokens_used }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ current.success }}</el-descriptions-item>
        </el-descriptions>
        <el-tabs>
          <el-tab-pane v-if="current.dockerfile_content" label="Dockerfile">
            <CodeViewer :code="current.dockerfile_content" filename="Dockerfile" />
          </el-tab-pane>
          <el-tab-pane v-if="current.compose_content" label="docker-compose.yml">
            <CodeViewer :code="current.compose_content" filename="docker-compose.yml" />
          </el-tab-pane>
          <el-tab-pane v-if="current.error_message" label="错误信息">
            <pre class="code-block">{{ current.error_message }}</pre>
          </el-tab-pane>
        </el-tabs>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import CodeViewer from '@/components/CodeViewer.vue'
import { historyApi } from '@/api/modules'
import { projectApi } from '@/api/project'

const loading = ref(false)
const tableData = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const filterProjectId = ref(null)
const projects = ref([])
const detailVisible = ref(false)
const current = ref(null)

async function loadList() {
  loading.value = true
  try {
    const res = await historyApi.generations({ page: page.value, page_size: pageSize.value, project_id: filterProjectId.value })
    tableData.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

async function loadProjects() {
  const res = await projectApi.list({ page: 1, page_size: 100 })
  projects.value = res.data.items
}

async function viewDetail(row) {
  const { generateApi } = await import('@/api/modules')
  const res = await generateApi.getGeneration(row.id)
  current.value = res.data
  detailVisible.value = true
}

onMounted(() => {
  loadProjects()
  loadList()
})
</script>
