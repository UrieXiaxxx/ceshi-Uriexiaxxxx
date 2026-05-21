<template>
  <div class="dashboard">
    <el-row :gutter="20">
      <el-col :span="6">
        <div class="stat-card">
          <div class="value">{{ stats.totalFiles }}</div>
          <div class="label">文件总数</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="value">{{ stats.totalTasks }}</div>
          <div class="label">任务总数</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="value">{{ stats.activeTasks }}</div>
          <div class="label">进行中</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="value">{{ stats.avgReadRate }}%</div>
          <div class="label">平均阅读率</div>
        </div>
      </el-col>
    </el-row>

    <div class="page-card" style="margin-top: 20px;">
      <h3>近期任务</h3>
      <el-table :data="recentTasks" style="width: 100%">
        <el-table-column prop="name" label="任务名称" />
        <el-table-column prop="read_rate" label="阅读率">
          <template #default="{ row }">{{ row.read_rate }}%</template>
        </el-table-column>
        <el-table-column prop="status" label="状态">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="deadline" label="截止时间">
          <template #default="{ row }">{{ formatDate(row.deadline) }}</template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getOverview } from '@/api/statistics'
import { getTaskList } from '@/api/task'

const stats = ref({ totalFiles: 0, totalTasks: 0, activeTasks: 0, avgReadRate: 0 })
const recentTasks = ref([])

const getStatusType = (status) => ({ active: 'success', expired: 'info', revoked: 'warning' }[status] || '')
const getStatusText = (status) => ({ active: '进行中', expired: '已到期', revoked: '已撤回' }[status] || status)
const formatDate = (date) => date ? new Date(date).toLocaleString('zh-CN') : ''

onMounted(async () => {
  try {
    const [overviewRes, tasksRes] = await Promise.all([
      getOverview(),
      getTaskList({ page: 1, page_size: 5 })
    ])
    stats.value = {
      totalFiles: overviewRes.total_files,
      totalTasks: overviewRes.total_tasks,
      activeTasks: overviewRes.active_tasks,
      avgReadRate: overviewRes.avg_read_rate
    }
    recentTasks.value = tasksRes.items || []
  } catch (error) {
    console.error('加载数据失败:', error)
  }
})
</script>

<style scoped>
.stat-card {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
  text-align: center;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}
.stat-card .value {
  font-size: 32px;
  font-weight: bold;
  color: #409eff;
}
.stat-card .label {
  font-size: 14px;
  color: #909399;
  margin-top: 8px;
}
</style>