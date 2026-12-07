<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>Docker 测试记录</span>
          <el-select v-model="filterGenId" placeholder="按生成记录筛选" clearable filterable style="width:240px" @change="loadList">
            <el-option v-for="g in generations" :key="g.id" :label="`#${g.id} ${g.gen_type}`" :value="g.id" />
          </el-select>
        </div>
      </template>
      <el-table v-loading="loading" :data="tableData" stripe>
        <el-table-column type="index" width="50" />
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="test_type" label="类型" width="90">
          <template #default="{ row }">
            <el-tag size="small">{{ row.test_type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="generation_id" label="生成记录ID" width="110" />
        <el-table-column prop="image_tag" label="镜像标签" min-width="180" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="exit_code" label="退出码" width="80" />
        <el-table-column prop="duration_ms" label="耗时(ms)" width="100" />
        <el-table-column prop="created_at" label="时间" width="170" />
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewLog(row)">日志</el-button>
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

    <el-dialog v-model="logVisible" title="测试日志详情" width="820px">
      <template v-if="current">
        <el-descriptions :column="2" border style="margin-bottom:12px">
          <el-descriptions-item label="类型">{{ current.test_type }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="statusType(current.status)" size="small">{{ current.status }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="镜像">{{ current.image_tag || '-' }}</el-descriptions-item>
          <el-descriptions-item label="容器ID">{{ current.container_id || '-' }}</el-descriptions-item>
          <el-descriptions-item label="退出码">{{ current.exit_code }}</el-descriptions-item>
          <el-descriptions-item label="耗时">{{ current.duration_ms }}ms</el-descriptions-item>
        </el-descriptions>
        <div style="font-size:13px;color:#606266;margin-bottom:4px">日志输出：</div>
        <pre class="code-block">{{ current.log_output || '(无输出)' }}</pre>
        <template v-if="current.error_message">
          <div style="font-size:13px;color:#f56c6c;margin:8px 0 4px">错误信息：</div>
          <pre class="code-block">{{ current.error_message }}</pre>
        </template>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { historyApi } from '@/api/modules'

const loading = ref(false)
const tableData = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const filterGenId = ref(null)
const generations = ref([])
const logVisible = ref(false)
const current = ref(null)

const statusType = (s) => ({ success: 'success', failed: 'danger', running: 'warning', timeout: 'warning', pending: 'info' }[s] || 'info')

async function loadList() {
  loading.value = true
  try {
    const res = await historyApi.tests({ page: page.value, page_size: pageSize.value, generation_id: filterGenId.value })
    tableData.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

async function loadGenerations() {
  const res = await historyApi.generations({ page: 1, page_size: 100 })
  generations.value = res.data.items
}

async function viewLog(row) {
  const res = await historyApi.getTest(row.id)
  current.value = res.data
  logVisible.value = true
}

onMounted(() => {
  loadGenerations()
  loadList()
})
</script>
