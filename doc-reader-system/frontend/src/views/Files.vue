<template>
  <div class="page-card">
    <div class="table-toolbar">
      <div class="left">
        <el-button type="primary" @click="handleUpload">上传文件</el-button>
      </div>
      <div class="right">
        <el-select v-model="filters.category" placeholder="分类" clearable style="width: 150px;" @change="loadData">
          <el-option label="公司制度" value="company_policy" />
          <el-option label="产品培训" value="product_training" />
          <el-option label="活动通知" value="activity_notice" />
        </el-select>
        <el-input v-model="filters.keyword" placeholder="搜索文件名" clearable style="width: 200px;" @keyup.enter="loadData" />
        <el-button type="primary" @click="loadData">搜索</el-button>
      </div>
    </div>

    <el-table :data="tableData" style="width: 100%" v-loading="loading">
      <el-table-column prop="name" label="文件名称" />
      <el-table-column prop="category" label="分类">
        <template #default="{ row }">{{ getCategoryText(row.category) }}</template>
      </el-table-column>
      <el-table-column prop="file_type" label="类型" width="80" />
      <el-table-column prop="file_size" label="大小" width="100">
        <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'danger'">{{ row.status === 1 ? '有效' : '已作废' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="上传时间" width="180">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="150">
        <template #default="{ row }">
          <el-button type="primary" text size="small" @click="handlePreview(row)">预览</el-button>
          <el-button v-if="row.status === 1" type="danger" text size="small" @click="handleVoid(row)">作废</el-button>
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

    <!-- 上传对话框 -->
    <el-dialog v-model="uploadVisible" title="上传文件" width="500px">
      <el-form :model="uploadForm" :rules="uploadRules" ref="uploadFormRef" label-width="80px">
        <el-form-item label="文件" prop="file">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :limit="1"
            accept=".ppt,.pptx,.pdf,.doc,.docx"
            :on-change="handleFileChange"
          >
            <el-button type="primary">选择文件</el-button>
            <template #tip>
              <div class="el-upload__tip">支持PPT、PDF、Word格式，最大20MB</div>
            </template>
          </el-upload>
        </el-form-item>
        <el-form-item label="分类" prop="category">
          <el-select v-model="uploadForm.category" placeholder="请选择分类">
            <el-option label="公司制度" value="company_policy" />
            <el-option label="产品培训" value="product_training" />
            <el-option label="活动通知" value="activity_notice" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="submitUpload">确定上传</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getFileList, uploadFile, voidFile, previewFile, downloadFile } from '@/api/file'

const filters = reactive({ category: '', keyword: '' })
const pagination = reactive({ page: 1, pageSize: 20, total: 0 })
const tableData = ref([])
const loading = ref(false)
const uploadVisible = ref(false)
const uploadRef = ref(null)
const uploadFormRef = ref(null)
const uploading = ref(false)
const uploadForm = reactive({ category: '', file: null })
const uploadRules = {
  category: [{ required: true, message: '请选择分类', trigger: 'change' }]
}

const getCategoryText = (category) => ({
  company_policy: '公司制度',
  product_training: '产品培训',
  activity_notice: '活动通知'
}[category] || category)

const formatSize = (bytes) => {
  if (!bytes) return '0 B'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(2) + ' MB'
}

const formatDate = (date) => date ? new Date(date).toLocaleString('zh-CN') : ''

const loadData = async () => {
  loading.value = true
  try {
    const res = await getFileList({
      page: pagination.page,
      page_size: pagination.pageSize,
      category: filters.category,
      keyword: filters.keyword
    })
    tableData.value = res.items || []
    pagination.total = res.total || 0
  } catch (error) {
    console.error('加载文件列表失败:', error)
  } finally {
    loading.value = false
  }
}

const handleUpload = () => {
  uploadForm.category = ''
  uploadForm.file = null
  uploadVisible.value = true
}

const handleFileChange = (file) => {
  uploadForm.file = file.raw
}

const submitUpload = async () => {
  const valid = await uploadFormRef.value.validate().catch(() => false)
  if (!valid) return
  if (!uploadForm.file) {
    ElMessage.warning('请选择文件')
    return
  }

  uploading.value = true
  try {
    const formData = new FormData()
    formData.append('file', uploadForm.file)
    formData.append('category', uploadForm.category)
    await uploadFile(formData)
    ElMessage.success('上传成功')
    uploadVisible.value = false
    loadData()
  } catch (error) {
    console.error('上传失败:', error)
  } finally {
    uploading.value = false
  }
}

const handlePreview = (row) => {
  if (row.status !== 1) {
    ElMessage.warning('该文件已作废，无法预览')
    return
  }
  previewFile(row.id)
}

const handleVoid = (row) => {
  ElMessageBox.prompt('请输入作废原因', '作废文件', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    inputPattern: /\S+/,
    inputErrorMessage: '请输入作废原因'
  }).then(async ({ value }) => {
    try {
      await voidFile(row.id, value)
      ElMessage.success('作废成功')
      loadData()
    } catch (error) {
      console.error('作废失败:', error)
    }
  })
}

onMounted(() => loadData())
</script>

<style scoped>
.table-toolbar { display: flex; justify-content: space-between; margin-bottom: 20px; }
.table-toolbar .right { display: flex; gap: 10px; }
</style>