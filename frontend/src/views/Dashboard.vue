<template>
  <div class="page-container">
    <el-row :gutter="20">
      <el-col :span="6" v-for="card in statCards" :key="card.key">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon" :style="{ background: card.color }">
              <el-icon :size="24"><component :is="card.icon" /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats[card.key] ?? '-' }}</div>
              <div class="stat-label">{{ card.label }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="14">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>生成与测试成功率</span>
              <el-tag size="small">实时</el-tag>
            </div>
          </template>
          <div ref="chartRef" style="height: 300px"></div>
        </el-card>
      </el-col>
      <el-col :span="10">
        <el-card>
          <template #header>
            <div class="card-header"><span>系统状态</span></div>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="LLM 服务">
              <el-tag :type="system.llm?.available ? 'success' : 'danger'" size="small">
                {{ system.llm?.available ? '可用' : '不可用' }}
              </el-tag>
              <span v-if="system.llm?.available" style="margin-left:8px;color:#909399">{{ system.llm.model }}</span>
            </el-descriptions-item>
            <el-descriptions-item label="Docker">
              <el-tag :type="system.docker?.available ? 'success' : 'danger'" size="small">
                {{ system.docker?.available ? '可用' : '不可用' }}
              </el-tag>
              <span v-if="system.docker?.available" style="margin-left:8px;color:#909399">v{{ system.docker.version }}</span>
            </el-descriptions-item>
          </el-descriptions>
          <div style="margin-top:16px">
            <el-button type="primary" @click="$router.push('/generate')">
              <el-icon><MagicStick /></el-icon> 立即生成 Dockerfile
            </el-button>
            <el-button @click="$router.push('/projects')">
              <el-icon><Folder /></el-icon> 我的项目
            </el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top: 20px">
      <template #header>
        <div class="card-header"><span>使用流程</span></div>
      </template>
      <el-steps :active="3" align-center>
        <el-step title="创建项目" description="描述项目或上传文件" icon="Folder" />
        <el-step title="技术栈解析" description="LLM 识别语言与依赖" icon="Search" />
        <el-step title="生成配置" description="Dockerfile + Compose" icon="MagicStick" />
        <el-step title="优化与测试" description="优化建议 + Docker 构建" icon="Cpu" />
      </el-steps>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { historyApi, systemApi } from '@/api/modules'

const stats = ref({})
const system = ref({})
const chartRef = ref()
let chart = null

const statCards = [
  { key: 'project_count', label: '项目总数', icon: 'Folder', color: '#409eff' },
  { key: 'generation_count', label: '生成次数', icon: 'MagicStick', color: '#67c23a' },
  { key: 'test_count', label: '测试次数', icon: 'Monitor', color: '#e6a23c' },
  { key: 'generation_success_rate', label: '生成成功率(%)', icon: 'CircleCheck', color: '#f56c6c' },
]

async function loadData() {
  try {
    const [statsRes, statusRes] = await Promise.all([historyApi.stats(), systemApi.status()])
    stats.value = statsRes.data
    system.value = statusRes.data
    await nextTick()
    renderChart()
  } catch (e) {
    /* ignore */
  }
}

function renderChart() {
  if (!chartRef.value) return
  chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['成功率(%)'] },
    grid: { left: '8%', right: '5%', bottom: '10%', top: '15%' },
    xAxis: { type: 'category', data: ['Dockerfile 生成', 'Compose 生成', 'Docker 构建', '容器运行'] },
    yAxis: { type: 'value', max: 100, axisLabel: { formatter: '{value}%' } },
    series: [
      {
        name: '成功率(%)',
        type: 'bar',
        data: [
          stats.value.generation_success_rate || 0,
          stats.value.generation_success_rate || 0,
          stats.value.test_success_rate || 0,
          stats.value.test_success_rate || 0,
        ],
        itemStyle: { color: '#409eff' },
        label: { show: true, position: 'top', formatter: '{c}%' },
      },
    ],
  })
}

onMounted(loadData)
</script>

<style scoped>
.stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
}
.stat-icon {
  width: 56px;
  height: 56px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}
.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}
.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}
</style>
