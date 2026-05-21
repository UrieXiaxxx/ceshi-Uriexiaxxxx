<template>
  <div class="page-card">
    <el-tabs v-model="activeTab" type="border-card" @tab-change="handleTabChange">
      <!-- 1. 任务维度 -->
      <el-tab-pane label="任务维度" name="task">
        <div class="filter-bar">
          <el-input v-model="taskFilter.keyword" placeholder="任务ID/名称" clearable style="width: 150px;" />
          <el-date-picker v-model="taskFilter.publishRange" type="daterange" start-placeholder="发布开始" end-placeholder="发布结束" style="width: 240px;" value-format="YYYY-MM-DD" />
          <el-date-picker v-model="taskFilter.deadlineRange" type="daterange" start-placeholder="截止开始" end-placeholder="截止结束" style="width: 240px;" value-format="YYYY-MM-DD" />
          <el-button type="primary" @click="loadTaskData">查询</el-button>
          <el-button type="success" @click="exportTaskData">导出Excel</el-button>
        </div>
        <el-table :data="taskData" v-loading="taskLoading" style="width: 100%">
          <el-table-column prop="task_id" label="任务ID" width="80" />
          <el-table-column prop="task_name" label="任务名称" />
          <el-table-column prop="publish_time" label="发布时间" width="160">
            <template #default="{ row }">{{ formatDateTime(row.publish_time) }}</template>
          </el-table-column>
          <el-table-column prop="deadline" label="截止时间" width="160">
            <template #default="{ row }">{{ formatDateTime(row.deadline) }}</template>
          </el-table-column>
          <el-table-column prop="total_stores" label="应阅读门店数" width="120" />
          <el-table-column prop="read_stores" label="已阅读门店数" width="120" />
          <el-table-column prop="unread_stores" label="未阅读门店数" width="120" />
          <el-table-column prop="read_rate" label="阅读率" width="100">
            <template #default="{ row }">
              <el-tag :type="getRateType(row.read_rate)">{{ row.read_rate }}%</el-tag>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination v-model:current-page="taskPage.page" v-model:page-size="taskPage.pageSize" :total="taskPage.total" :page-sizes="[20, 50, 100]" layout="total, sizes, prev, pager, next" style="margin-top: 15px; justify-content: flex-end;" @change="loadTaskData" />
      </el-tab-pane>

      <!-- 2. 门店维度 -->
      <el-tab-pane label="门店维度" name="store">
        <div class="filter-bar">
          <el-select v-model="storeFilter.task_id" placeholder="选择任务" clearable style="width: 200px;">
            <el-option v-for="t in filterOptions.tasks" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
          <el-select v-model="storeFilter.area_name" placeholder="大区" clearable style="width: 120px;" @change="storeFilter.piece_area = ''">
            <el-option v-for="a in filterOptions.areas" :key="a" :label="a" :value="a" />
          </el-select>
          <el-select v-model="storeFilter.piece_area" placeholder="片区" clearable style="width: 120px;">
            <el-option v-for="p in filteredPieces" :key="p" :label="p" :value="p" />
          </el-select>
          <el-input v-model="storeFilter.store_keyword" placeholder="门店编码/名称" clearable style="width: 150px;" />
          <el-select v-model="storeFilter.is_read" placeholder="阅读状态" clearable style="width: 100px;">
            <el-option label="已阅读" :value="1" />
            <el-option label="未阅读" :value="0" />
          </el-select>
          <el-button type="primary" @click="loadStoreData">查询</el-button>
          <el-button type="success" @click="exportStoreData">导出Excel</el-button>
        </div>
        <el-table :data="storeData" v-loading="storeLoading" style="width: 100%">
          <el-table-column prop="store_code" label="门店编码" width="100" />
          <el-table-column prop="store_name" label="门店名称" />
          <el-table-column prop="piece_area" label="片区" width="100" />
          <el-table-column prop="area_name" label="大区" width="100" />
          <el-table-column prop="task_name" label="任务名称" width="150" />
          <el-table-column prop="publish_time" label="发布时间" width="140">
            <template #default="{ row }">{{ formatDate(row.publish_time) }}</template>
          </el-table-column>
          <el-table-column prop="deadline" label="截止时间" width="140">
            <template #default="{ row }">{{ formatDate(row.deadline) }}</template>
          </el-table-column>
          <el-table-column prop="is_read" label="阅读状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.is_read ? 'success' : 'info'">{{ row.is_read ? '已阅读' : '未阅读' }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="read_time" label="阅读时间" width="140">
            <template #default="{ row }">{{ formatDateTime(row.read_time) }}</template>
          </el-table-column>
        </el-table>
        <el-pagination v-model:current-page="storePage.page" v-model:page-size="storePage.pageSize" :total="storePage.total" :page-sizes="[20, 50, 100]" layout="total, sizes, prev, pager, next" style="margin-top: 15px; justify-content: flex-end;" @change="loadStoreData" />
      </el-tab-pane>

      <!-- 3. 片区维度 -->
      <el-tab-pane label="片区维度" name="piece">
        <div class="filter-bar">
          <el-select v-model="pieceFilter.task_id" placeholder="选择任务" clearable style="width: 200px;">
            <el-option v-for="t in filterOptions.tasks" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
          <el-select v-model="pieceFilter.area_name" placeholder="大区" clearable style="width: 120px;">
            <el-option v-for="a in filterOptions.areas" :key="a" :label="a" :value="a" />
          </el-select>
          <el-select v-model="pieceFilter.piece_area" placeholder="片区" clearable style="width: 120px;">
            <el-option v-for="p in filterOptions.pieces" :key="p" :label="p" :value="p" />
          </el-select>
          <el-button type="primary" @click="loadPieceData">查询</el-button>
          <el-button type="success" @click="exportPieceData">导出Excel</el-button>
        </div>
        <el-table :data="pieceData" v-loading="pieceLoading" style="width: 100%">
          <el-table-column prop="piece_area" label="片区名称" />
          <el-table-column prop="area_name" label="所属大区" width="120" />
          <el-table-column prop="total_stores" label="应阅读门店数" width="120" />
          <el-table-column prop="read_stores" label="已阅读门店数" width="120" />
          <el-table-column prop="unread_stores" label="未阅读门店数" width="120" />
          <el-table-column prop="read_rate" label="阅读率" width="100">
            <template #default="{ row }">
              <el-tag :type="getRateType(row.read_rate)">{{ row.read_rate }}%</el-tag>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination v-model:current-page="piecePage.page" v-model:page-size="piecePage.pageSize" :total="piecePage.total" :page-sizes="[20, 50, 100]" layout="total, sizes, prev, pager, next" style="margin-top: 15px; justify-content: flex-end;" @change="loadPieceData" />
      </el-tab-pane>

      <!-- 4. 大区维度 -->
      <el-tab-pane label="大区维度" name="area">
        <div class="filter-bar">
          <el-select v-model="areaFilter.task_id" placeholder="选择任务" clearable style="width: 200px;">
            <el-option v-for="t in filterOptions.tasks" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
          <el-select v-model="areaFilter.area_name" placeholder="大区" clearable style="width: 120px;">
            <el-option v-for="a in filterOptions.areas" :key="a" :label="a" :value="a" />
          </el-select>
          <el-button type="primary" @click="loadAreaData">查询</el-button>
          <el-button type="success" @click="exportAreaData">导出Excel</el-button>
        </div>
        <el-table :data="areaData" v-loading="areaLoading" style="width: 100%">
          <el-table-column prop="area_name" label="大区名称" />
          <el-table-column prop="total_stores" label="应阅读门店数" width="120" />
          <el-table-column prop="read_stores" label="已阅读门店数" width="120" />
          <el-table-column prop="unread_stores" label="未阅读门店数" width="120" />
          <el-table-column prop="read_rate" label="阅读率" width="100">
            <template #default="{ row }">
              <el-tag :type="getRateType(row.read_rate)">{{ row.read_rate }}%</el-tag>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination v-model:current-page="areaPage.page" v-model:page-size="areaPage.pageSize" :total="areaPage.total" :page-sizes="[20, 50, 100]" layout="total, sizes, prev, pager, next" style="margin-top: 15px; justify-content: flex-end;" @change="loadAreaData" />
      </el-tab-pane>

      <!-- 5. 时间维度 -->
      <el-tab-pane label="时间维度" name="time">
        <div class="filter-bar">
          <el-select v-model="timeFilter.task_id" placeholder="选择任务" clearable style="width: 200px;">
            <el-option v-for="t in filterOptions.tasks" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
          <el-select v-model="timeFilter.area_name" placeholder="大区" clearable style="width: 120px;">
            <el-option v-for="a in filterOptions.areas" :key="a" :label="a" :value="a" />
          </el-select>
          <el-select v-model="timeFilter.granularity" placeholder="统计粒度" style="width: 100px;">
            <el-option label="按日" value="day" />
            <el-option label="按周" value="week" />
            <el-option label="按月" value="month" />
          </el-select>
          <el-date-picker v-model="timeFilter.dateRange" type="daterange" start-placeholder="开始日期" end-placeholder="结束日期" style="width: 240px;" value-format="YYYY-MM-DD" />
          <el-button type="primary" @click="loadTimeData">查询</el-button>
          <el-button type="success" @click="exportTimeData">导出Excel</el-button>
        </div>
        <el-table :data="timeData" v-loading="timeLoading" style="width: 100%">
          <el-table-column prop="time_period" label="统计日期" width="120" />
          <el-table-column prop="cumulative_total" label="累计应阅读门店数" width="150" />
          <el-table-column prop="cumulative_read" label="累计已阅读门店数" width="150" />
          <el-table-column prop="cumulative_unread" label="累计未阅读门店数" width="150" />
          <el-table-column prop="cumulative_rate" label="累计阅读率" width="120">
            <template #default="{ row }">
              <el-tag :type="getRateType(row.cumulative_rate)">{{ row.cumulative_rate }}%</el-tag>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination v-model:current-page="timePage.page" v-model:page-size="timePage.pageSize" :total="timePage.total" :page-sizes="[20, 50, 100]" layout="total, sizes, prev, pager, next" style="margin-top: 15px; justify-content: flex-end;" @change="loadTimeData" />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getFilterOptions, getStatsByTask, getStatsByStore, getStatsByPiece, getStatsByArea, getStatsByTime, exportStatsByTask, exportStatsByStore, exportStatsByPiece, exportStatsByArea, exportStatsByTime } from '@/api/statistics'

const activeTab = ref('task')
const filterOptions = ref({ areas: [], pieces: [], tasks: [] })

// 格式化函数
const formatDate = (d) => d ? d.slice(0, 10) : ''
const formatDateTime = (d) => d ? d.slice(0, 16).replace('T', ' ') : ''
const getRateType = (rate) => rate >= 80 ? 'success' : rate >= 50 ? 'warning' : 'danger'

// 片区筛选（根据大区）
const filteredPieces = computed(() => {
  if (!storeFilter.area_name) return filterOptions.value.pieces
  return filterOptions.value.pieces.filter(p => p)
})

// 任务维度
const taskFilter = reactive({ keyword: '', publishRange: null, deadlineRange: null })
const taskData = ref([])
const taskLoading = ref(false)
const taskPage = reactive({ page: 1, pageSize: 20, total: 0 })

const loadTaskData = async () => {
  taskLoading.value = true
  try {
    const params = { page: taskPage.page, page_size: taskPage.pageSize }
    if (taskFilter.keyword) params.keyword = taskFilter.keyword
    if (taskFilter.publishRange) {
      params.publish_start = taskFilter.publishRange[0]
      params.publish_end = taskFilter.publishRange[1]
    }
    if (taskFilter.deadlineRange) {
      params.deadline_start = taskFilter.deadlineRange[0]
      params.deadline_end = taskFilter.deadlineRange[1]
    }
    const res = await getStatsByTask(params)
    taskData.value = res.items || []
    taskPage.total = res.total || 0
  } catch (e) { console.error(e) }
  finally { taskLoading.value = false }
}

const exportTaskData = async () => {
  try {
    const blob = await exportStatsByTask(taskFilter)
    downloadBlob(blob, '任务维度阅读率报表.xlsx')
  } catch (e) { ElMessage.error('导出失败') }
}

// 门店维度
const storeFilter = reactive({ task_id: null, area_name: '', piece_area: '', store_keyword: '', is_read: null })
const storeData = ref([])
const storeLoading = ref(false)
const storePage = reactive({ page: 1, pageSize: 20, total: 0 })

const loadStoreData = async () => {
  storeLoading.value = true
  try {
    const params = { page: storePage.page, page_size: storePage.pageSize }
    if (storeFilter.task_id) params.task_id = storeFilter.task_id
    if (storeFilter.area_name) params.area_name = storeFilter.area_name
    if (storeFilter.piece_area) params.piece_area = storeFilter.piece_area
    if (storeFilter.store_keyword) params.store_keyword = storeFilter.store_keyword
    if (storeFilter.is_read !== null) params.is_read = storeFilter.is_read
    const res = await getStatsByStore(params)
    storeData.value = res.items || []
    storePage.total = res.total || 0
  } catch (e) { console.error(e) }
  finally { storeLoading.value = false }
}

const exportStoreData = async () => {
  try {
    const blob = await exportStatsByStore(storeFilter)
    downloadBlob(blob, '门店维度阅读率报表.xlsx')
  } catch (e) { ElMessage.error('导出失败') }
}

// 片区维度
const pieceFilter = reactive({ task_id: null, area_name: '', piece_area: '' })
const pieceData = ref([])
const pieceLoading = ref(false)
const piecePage = reactive({ page: 1, pageSize: 20, total: 0 })

const loadPieceData = async () => {
  pieceLoading.value = true
  try {
    const params = { page: piecePage.page, page_size: piecePage.pageSize }
    if (pieceFilter.task_id) params.task_id = pieceFilter.task_id
    if (pieceFilter.area_name) params.area_name = pieceFilter.area_name
    if (pieceFilter.piece_area) params.piece_area = pieceFilter.piece_area
    const res = await getStatsByPiece(params)
    pieceData.value = res.items || []
    piecePage.total = res.total || 0
  } catch (e) { console.error(e) }
  finally { pieceLoading.value = false }
}

const exportPieceData = async () => {
  try {
    const blob = await exportStatsByPiece(pieceFilter)
    downloadBlob(blob, '片区维度阅读率报表.xlsx')
  } catch (e) { ElMessage.error('导出失败') }
}

// 大区维度
const areaFilter = reactive({ task_id: null, area_name: '' })
const areaData = ref([])
const areaLoading = ref(false)
const areaPage = reactive({ page: 1, pageSize: 20, total: 0 })

const loadAreaData = async () => {
  areaLoading.value = true
  try {
    const params = { page: areaPage.page, page_size: areaPage.pageSize }
    if (areaFilter.task_id) params.task_id = areaFilter.task_id
    if (areaFilter.area_name) params.area_name = areaFilter.area_name
    const res = await getStatsByArea(params)
    areaData.value = res.items || []
    areaPage.total = res.total || 0
  } catch (e) { console.error(e) }
  finally { areaLoading.value = false }
}

const exportAreaData = async () => {
  try {
    const blob = await exportStatsByArea(areaFilter)
    downloadBlob(blob, '大区维度阅读率报表.xlsx')
  } catch (e) { ElMessage.error('导出失败') }
}

// 时间维度
const timeFilter = reactive({ task_id: null, area_name: '', granularity: 'day', dateRange: null })
const timeData = ref([])
const timeLoading = ref(false)
const timePage = reactive({ page: 1, pageSize: 20, total: 0 })

const loadTimeData = async () => {
  timeLoading.value = true
  try {
    const params = { page: timePage.page, page_size: timePage.pageSize, granularity: timeFilter.granularity }
    if (timeFilter.task_id) params.task_id = timeFilter.task_id
    if (timeFilter.area_name) params.area_name = timeFilter.area_name
    if (timeFilter.dateRange) {
      params.start_date = timeFilter.dateRange[0]
      params.end_date = timeFilter.dateRange[1]
    }
    const res = await getStatsByTime(params)
    timeData.value = res.items || []
    timePage.total = res.total || 0
  } catch (e) { console.error(e) }
  finally { timeLoading.value = false }
}

const exportTimeData = async () => {
  try {
    const blob = await exportStatsByTime(timeFilter)
    downloadBlob(blob, '时间维度阅读率报表.xlsx')
  } catch (e) { ElMessage.error('导出失败') }
}

// 下载Blob
const downloadBlob = (blob, filename) => {
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)
  ElMessage.success('导出成功')
}

// Tab切换
const handleTabChange = (tab) => {
  if (tab === 'task') loadTaskData()
  else if (tab === 'store') loadStoreData()
  else if (tab === 'piece') loadPieceData()
  else if (tab === 'area') loadAreaData()
  else if (tab === 'time') loadTimeData()
}

onMounted(async () => {
  try {
    const res = await getFilterOptions()
    filterOptions.value = res
  } catch (e) { console.error(e) }
  loadTaskData()
})
</script>

<style scoped>
.filter-bar { display: flex; gap: 10px; margin-bottom: 15px; flex-wrap: wrap; }
</style>