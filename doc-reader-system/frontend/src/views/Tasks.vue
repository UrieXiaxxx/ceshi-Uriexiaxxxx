<template>
  <div class="page-card">
    <div class="table-toolbar">
      <div class="left">
        <el-button type="primary" @click="handleCreate">新建任务</el-button>
      </div>
      <div class="right">
        <el-select v-model="filters.category" placeholder="任务分类" clearable style="width: 140px;" @change="loadData">
          <el-option label="公司制度" value="company_policy" />
          <el-option label="产品培训" value="product_training" />
          <el-option label="活动通知" value="activity_notice" />
        </el-select>
        <el-select v-model="filters.status" placeholder="状态" clearable style="width: 120px;" @change="loadData">
          <el-option label="进行中" value="active" />
          <el-option label="已到期" value="expired" />
          <el-option label="已撤回" value="revoked" />
        </el-select>
        <el-input v-model="filters.keyword" placeholder="搜索任务名" clearable style="width: 200px;" @keyup.enter="loadData" />
        <el-button type="primary" @click="loadData">搜索</el-button>
      </div>
    </div>

    <el-table :data="tableData" style="width: 100%" v-loading="loading">
      <el-table-column prop="name" label="任务名称" />
      <el-table-column prop="category" label="任务分类" width="120">
        <template #default="{ row }">
          <el-tag :type="getCategoryType(row.category)">{{ getCategoryText(row.category) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="store_count" label="下发门店" width="100" />
      <el-table-column prop="read_rate" label="阅读率" width="100">
        <template #default="{ row }">{{ row.read_rate }}%</template>
      </el-table-column>
      <el-table-column prop="deadline" label="截止时间" width="180">
        <template #default="{ row }">{{ formatDate(row.deadline) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="200">
        <template #default="{ row }">
          <el-button type="primary" text size="small" @click="handleDetail(row)">明细</el-button>
          <el-button v-if="row.status === 'draft'" type="success" text size="small" @click="handlePublish(row)">下发</el-button>
          <el-button v-if="row.status === 'active'" type="warning" text size="small" @click="handleRevoke(row)">撤回</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination
      v-model:current-page="pagination.page"
      v-model:page-size="pagination.pageSize"
      :total="pagination.total"
      :page-sizes="[10, 20, 50]"
      layout="total, sizes, prev, pager, next"
      style="margin-top: 20px; justify-content: flex-end;"
      @change="loadData"
    />

    <!-- 明细对话框 -->
    <el-dialog v-model="detailVisible" title="任务明细" width="900px">
      <div style="margin-bottom: 15px;">
        <el-button type="success" @click="handleExport">导出Excel</el-button>
      </div>
      <el-table :data="detailData" style="width: 100%">
        <el-table-column prop="store_code" label="门店编码" width="120" />
        <el-table-column prop="store_name" label="门店名称" />
        <el-table-column prop="area_name" label="大区" width="100" />
        <el-table-column prop="piece_area" label="片区" width="100" />
        <el-table-column prop="is_read" label="是否已读" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_read ? 'success' : 'info'">{{ row.is_read ? '已读' : '未读' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="first_read_at" label="阅读时间" width="180">
          <template #default="{ row }">{{ row.first_read_at ? formatDate(row.first_read_at) : '-' }}</template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 新建任务对话框 -->
    <el-dialog v-model="createVisible" title="新建任务" width="700px">
      <el-form :model="createForm" :rules="createRules" ref="createFormRef" label-width="100px">
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="createForm.name" placeholder="请输入任务名称" />
        </el-form-item>
        <el-form-item label="任务分类" prop="category">
          <el-select v-model="createForm.category" placeholder="请选择任务分类" style="width: 100%;" @change="handleCategoryChange">
            <el-option label="公司制度" value="company_policy" />
            <el-option label="产品培训" value="product_training" />
            <el-option label="活动通知" value="activity_notice" />
          </el-select>
        </el-form-item>
        <el-form-item label="关联文件" prop="file_id">
          <el-select v-model="createForm.file_id" placeholder="请先选择任务分类" style="width: 100%;" :disabled="!createForm.category">
            <el-option v-for="file in fileList" :key="file.id" :label="file.name" :value="file.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="截止时间" prop="deadline">
          <el-date-picker v-model="createForm.deadline" type="datetime" placeholder="选择截止时间" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="下发范围" prop="scope_type">
          <el-radio-group v-model="createForm.scope_type" @change="handleScopeTypeChange">
            <el-radio value="all">全部门店</el-radio>
            <el-radio value="filter">按条件筛选</el-radio>
            <el-radio value="import">导入Excel</el-radio>
          </el-radio-group>
        </el-form-item>

        <!-- 按条件筛选 -->
        <template v-if="createForm.scope_type === 'filter'">
          <el-form-item label="大区">
            <el-select v-model="filterForm.area_name" placeholder="选择大区" clearable style="width: 100%;" @change="loadFilteredStores">
              <el-option v-for="area in filterOptions.areas" :key="area" :label="area" :value="area" />
            </el-select>
          </el-form-item>
          <el-form-item label="片区">
            <el-select v-model="filterForm.piece_area" placeholder="选择片区" clearable style="width: 100%;" @change="loadFilteredStores">
              <el-option v-for="piece in filterOptions.pieces" :key="piece" :label="piece" :value="piece" />
            </el-select>
          </el-form-item>
          <el-form-item label="城市">
            <el-select v-model="filterForm.city" placeholder="选择城市" clearable style="width: 100%;" @change="loadFilteredStores">
              <el-option v-for="city in filterOptions.cities" :key="city" :label="city" :value="city" />
            </el-select>
          </el-form-item>
          <el-form-item label="已选门店">
            <div style="color: #409eff;">共 {{ selectedStores.length }} 家门店</div>
          </el-form-item>
        </template>

        <!-- 导入Excel -->
        <template v-if="createForm.scope_type === 'import'">
          <el-form-item label="Excel文件">
            <el-upload
              ref="uploadRef"
              :auto-upload="false"
              :limit="1"
              accept=".xlsx,.xls"
              :on-change="handleExcelChange"
            >
              <el-button type="primary">选择Excel文件</el-button>
              <template #tip>
                <div class="el-upload__tip">
                  Excel第一列需包含门店编码(storeId)，支持.xlsx/.xls格式
                </div>
              </template>
            </el-upload>
          </el-form-item>
          <el-form-item label="已选门店" v-if="selectedStores.length > 0">
            <div style="color: #409eff;">共 {{ selectedStores.length }} 家门店</div>
            <div style="max-height: 200px; overflow-y: auto; margin-top: 10px;">
              <el-tag v-for="store in selectedStores.slice(0, 20)" :key="store.store_id" style="margin: 2px;">
                {{ store.store_name }}
              </el-tag>
              <span v-if="selectedStores.length > 20" style="color: #909399;">...等{{ selectedStores.length }}家</span>
            </div>
          </el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="submitCreate">创建任务</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getTaskList, publishTask, revokeTask, getTaskStores, createTask, exportTaskStores } from '@/api/task'
import { getFileList } from '@/api/file'
import { getStoreFilters, getStoresByFilter, getStoresByIds } from '@/api/admin'
import * as XLSX from 'xlsx'

const filters = reactive({ status: '', category: '', keyword: '' })
const pagination = reactive({ page: 1, pageSize: 20, total: 0 })
const tableData = ref([])
const loading = ref(false)

const detailVisible = ref(false)
const detailData = ref([])
const currentTaskId = ref(null)

// 新建任务相关
const createVisible = ref(false)
const createFormRef = ref(null)
const creating = ref(false)
const fileList = ref([])
const uploadRef = ref(null)
const selectedStores = ref([])

const createForm = reactive({
  name: '',
  category: '',
  file_id: null,
  deadline: '',
  scope_type: 'all'
})

const createRules = {
  name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  category: [{ required: true, message: '请选择任务分类', trigger: 'change' }],
  file_id: [{ required: true, message: '请选择文件', trigger: 'change' }],
  deadline: [{ required: true, message: '请选择截止时间', trigger: 'change' }]
}

// 筛选相关
const filterOptions = reactive({ areas: [], pieces: [], cities: [] })
const filterForm = reactive({ area_name: '', piece_area: '', city: '' })

const getStatusType = (status) => ({ active: 'success', expired: 'info', revoked: 'warning', draft: '' }[status] || '')
const getStatusText = (status) => ({ active: '进行中', expired: '已到期', revoked: '已撤回', draft: '草稿' }[status] || status)
const getCategoryType = (category) => ({ company_policy: 'primary', product_training: 'success', activity_notice: 'warning' }[category] || '')
const getCategoryText = (category) => ({ company_policy: '公司制度', product_training: '产品培训', activity_notice: '活动通知' }[category] || category)
const formatDate = (date) => {
  if (!date) return ''
  // 如果是UTC时间字符串（以Z结尾或不带时区），转换为本地时间
  const d = new Date(date)
  return d.toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' })
}

const loadData = async () => {
  loading.value = true
  try {
    const res = await getTaskList({ page: pagination.page, page_size: pagination.pageSize, ...filters })
    tableData.value = res.items || []
    pagination.total = res.total || 0
  } catch (error) {
    console.error('加载任务列表失败:', error)
  } finally {
    loading.value = false
  }
}

const loadFiles = async () => {
  if (!createForm.category) {
    fileList.value = []
    return
  }
  try {
    const res = await getFileList({ page: 1, page_size: 100, status: 1, category: createForm.category })
    fileList.value = res.items || []
  } catch (error) {
    console.error('加载文件列表失败:', error)
  }
}

const handleCategoryChange = () => {
  createForm.file_id = null
  loadFiles()
}

const loadFilterOptions = async () => {
  try {
    const res = await getStoreFilters()
    filterOptions.areas = res.areas || []
    filterOptions.pieces = res.pieces || []
    filterOptions.cities = res.cities || []
  } catch (error) {
    console.error('加载筛选选项失败:', error)
  }
}

const loadFilteredStores = async () => {
  try {
    const res = await getStoresByFilter({
      area_name: filterForm.area_name || undefined,
      piece_area: filterForm.piece_area || undefined,
      city: filterForm.city || undefined
    })
    selectedStores.value = res.items || []
  } catch (error) {
    console.error('加载门店失败:', error)
    selectedStores.value = []
  }
}

const handleScopeTypeChange = () => {
  selectedStores.value = []
  if (createForm.scope_type === 'filter') {
    loadFilterOptions()
  }
}

const handleExcelChange = async (file) => {
  try {
    const data = await file.raw.arrayBuffer()
    const workbook = XLSX.read(data)
    const sheetName = workbook.SheetNames[0]
    const sheet = workbook.Sheets[sheetName]
    const jsonData = XLSX.utils.sheet_to_json(sheet, { header: 1 })

    // 获取第一列数据（跳过表头）
    const storeIds = []
    for (let i = 1; i < jsonData.length; i++) {
      const row = jsonData[i]
      if (row && row[0]) {
        storeIds.push(String(row[0]))
      }
    }

    if (storeIds.length === 0) {
      ElMessage.warning('Excel中没有找到门店编码')
      return
    }

    // 根据门店ID获取门店信息
    const res = await getStoresByIds(storeIds)
    selectedStores.value = res.items || []
    ElMessage.success(`成功导入 ${selectedStores.value.length} 家门店`)
  } catch (error) {
    console.error('解析Excel失败:', error)
    ElMessage.error('解析Excel失败，请检查文件格式')
  }
}

const handleCreate = () => {
  createForm.name = ''
  createForm.category = ''
  createForm.file_id = null
  createForm.deadline = ''
  createForm.scope_type = 'all'
  filterForm.area_name = ''
  filterForm.piece_area = ''
  filterForm.city = ''
  selectedStores.value = []
  fileList.value = []
  createVisible.value = true
}

const submitCreate = async () => {
  const valid = await createFormRef.value.validate().catch(() => false)
  if (!valid) return

  // 验证门店选择
  if (createForm.scope_type === 'filter' && selectedStores.value.length === 0) {
    ElMessage.warning('请选择筛选条件以获取门店')
    return
  }
  if (createForm.scope_type === 'import' && selectedStores.value.length === 0) {
    ElMessage.warning('请导入Excel文件')
    return
  }

  creating.value = true
  try {
    const data = {
      name: createForm.name,
      category: createForm.category,
      file_id: createForm.file_id,
      deadline: createForm.deadline,
      scope_type: createForm.scope_type === 'all' ? 'all' : 'store',
      scope_data: createForm.scope_type === 'all' ? [] : selectedStores.value.map(s => s.id)
    }
    await createTask(data)
    ElMessage.success('创建成功')
    createVisible.value = false
    loadData()
  } catch (error) {
    console.error('创建失败:', error)
  } finally {
    creating.value = false
  }
}

const handlePublish = async (row) => {
  try {
    await publishTask(row.id)
    ElMessage.success('下发成功')
    loadData()
  } catch (error) {
    console.error('下发失败:', error)
  }
}

const handleRevoke = (row) => {
  ElMessageBox.prompt('请输入撤回原因', '撤回任务', {
    confirmButtonText: '确定',
    cancelButtonText: '取消'
  }).then(async ({ value }) => {
    try {
      await revokeTask(row.id, value)
      ElMessage.success('撤回成功')
      loadData()
    } catch (error) {
      console.error('撤回失败:', error)
    }
  })
}

const handleDetail = async (row) => {
  try {
    currentTaskId.value = row.id
    const res = await getTaskStores(row.id)
    detailData.value = res.items || []
    detailVisible.value = true
  } catch (error) {
    console.error('加载明细失败:', error)
  }
}

const handleExport = async () => {
  if (!currentTaskId.value) return
  try {
    const blob = await exportTaskStores(currentTaskId.value)
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `任务明细_${new Date().toISOString().slice(0,10)}.xlsx`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (error) {
    console.error('导出失败:', error)
    ElMessage.error('导出失败')
  }
}

onMounted(() => loadData())
</script>

<style scoped>
.table-toolbar { display: flex; justify-content: space-between; margin-bottom: 20px; }
.table-toolbar .right { display: flex; gap: 10px; }
</style>