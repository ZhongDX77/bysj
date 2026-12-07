<template>
  <div class="code-viewer">
    <div class="toolbar">
      <span class="filename">{{ filename || 'output' }}</span>
      <div class="actions">
        <el-button text size="small" @click="copy">
          <el-icon><DocumentCopy /></el-icon> 复制
        </el-button>
        <el-button text size="small" @click="download" v-if="filename">
          <el-icon><Download /></el-icon> 下载
        </el-button>
      </div>
    </div>
    <pre class="code-content" :class="theme"><code>{{ code }}</code></pre>
  </div>
</template>

<script setup>
import { ElMessage } from 'element-plus'

const props = defineProps({
  code: { type: String, default: '' },
  filename: { type: String, default: '' },
  theme: { type: String, default: 'dark' },
})

async function copy() {
  try {
    await navigator.clipboard.writeText(props.code)
    ElMessage.success('已复制到剪贴板')
  } catch (e) {
    ElMessage.error('复制失败')
  }
}

function download() {
  const blob = new Blob([props.code], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = props.filename || 'output.txt'
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.code-viewer {
  border: 1px solid #dcdfe6;
  border-radius: 6px;
  overflow: hidden;
}
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 12px;
  background: #f5f7fa;
  border-bottom: 1px solid #ebeef5;
}
.filename {
  font-size: 13px;
  color: #606266;
  font-family: monospace;
}
.code-content {
  margin: 0;
  padding: 16px;
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 13px;
  line-height: 1.6;
  max-height: 500px;
  overflow: auto;
  white-space: pre;
}
.code-content.dark {
  background: #1e1e1e;
  color: #d4d4d4;
}
.code-content.light {
  background: #f6f8fa;
  color: #24292e;
}
</style>
