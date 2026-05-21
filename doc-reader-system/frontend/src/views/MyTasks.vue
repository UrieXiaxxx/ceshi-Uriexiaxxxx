<template>
  <div class="page-card">
    <div class="toolbar">
      <el-select v-model="filters.category" placeholder="任务分类" clearable style="width: 140px;" @change="loadData">
        <el-option label="公司制度" value="company_policy" />
        <el-option label="产品培训" value="product_training" />
        <el-option label="活动通知" value="activity_notice" />
      </el-select>
    </div>
    <el-table :data="tableData" style="width: 100%" v-loading="loading">
      <el-table-column prop="name" label="任务名称" />
      <el-table-column prop="category" label="任务分类" width="120">
        <template #default="{ row }">
          <el-tag :type="getCategoryType(row.category)">{{ getCategoryText(row.category) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="file_name" label="关联文件" width="200">
        <template #default="{ row }">{{ row.file?.name || '-' }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="deadline" label="截止时间" width="180">
        <template #default="{ row }">{{ formatDate(row.deadline) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="150">
        <template #default="{ row }">
          <el-button type="primary" text size="small" @click="handlePreview(row)">预览</el-button>
          <el-button type="success" text size="small" @click="handleDownload(row)">下载</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getTaskList } from '@/api/task'
import { previewFile, downloadFile } from '@/api/file'

const tableData = ref([])
const loading = ref(false)
const filters = reactive({ category: '' })

const getStatusType = (status) => ({ active: 'success', expired: 'info' }[status] || '')
const getStatusText = (status) => ({ active: '进行中', expired: '已到期' }[status] || status)
const getCategoryType = (category) => ({ company_policy: 'primary', product_training: 'success', activity_notice: 'warning' }[category] || '')
const getCategoryText = (category) => ({ company_policy: '公司制度', product_training: '产品培训', activity_notice: '活动通知' }[category] || category)
const formatDate = (date) => {
  if (!date) return ''
  // 如果是UTC时间字符串，转换为本地时间
  const d = new Date(date)
  return d.toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' })
}

const loadData = async () => {
  loading.value = true
  try {
    const res = await getTaskList({ page: 1, page_size: 50, status: 'active', ...filters })
    tableData.value = res.items || []
  } catch (error) {
    console.error('加载任务失败:', error)
  } finally {
    loading.value = false
  }
}

const handlePreview = (row) => {
  if (!row.file_id) {
    ElMessage.warning('该任务没有关联文件')
    return
  }
  previewFile(row.file_id, row.id)
}

const handleDownload = (row) => {
  if (!row.file_id) {
    ElMessage.warning('该任务没有关联文件')
    return
  }
  const filename = row.file?.original_name || row.file?.name || 'file'
  downloadFile(row.file_id, filename, row.id)
}

onMounted(() => loadData())
</script>

<style scoped>
.toolbar {
  margin-bottom: 15px;
}
</style>