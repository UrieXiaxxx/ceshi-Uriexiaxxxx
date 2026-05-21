<template>
  <div class="import-page">
    <!-- 文件上传区域 -->
    <el-card class="upload-card">
      <template #header>
        <div class="card-header">
          <span>文件上传</span>
          <span class="tip">支持 Excel (.xlsx/.xls) 和 CSV 文件，最大 50MB</span>
        </div>
      </template>

      <el-upload
        ref="uploadRef"
        class="upload-area"
        drag
        :auto-upload="false"
        :show-file-list="false"
        :on-change="handleFileChange"
        accept=".xlsx,.xls,.csv"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">
          将文件拖到此处，或<em>点击上传</em>
        </div>
      </el-upload>

      <div v-if="fileInfo" class="file-info">
        <el-descriptions :column="4" border>
          <el-descriptions-item label="文件名">{{ fileInfo.filename }}</el-descriptions-item>
          <el-descriptions-item label="总行数">{{ fileInfo.total_rows }}</el-descriptions-item>
          <el-descriptions-item label="有效数据">{{ fileInfo.valid_rows }}</el-descriptions-item>
          <el-descriptions-item label="错误数据">
            <el-tag v-if="fileInfo.error_rows > 0" type="danger">{{ fileInfo.error_rows }}</el-tag>
            <el-tag v-else type="success">0</el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 错误数据预览 -->
        <div v-if="fileInfo.error_rows > 0" class="error-preview">
          <el-alert type="warning" :closable="false">
            <template #title>
              发现 {{ fileInfo.error_rows }} 条数据格式错误，请检查后重新上传
            </template>
          </el-alert>
          <el-table :data="fileInfo.error_preview" stripe max-height="200">
            <el-table-column prop="row" label="行号" width="80" />
            <el-table-column prop="errors" label="错误信息">
              <template #default="{ row }">
                <span v-for="(err, idx) in row.errors" :key="idx">{{ err }}; </span>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- 导入按钮 -->
        <div class="action-buttons">
          <el-button type="primary" size="large" @click="startImport" :disabled="fileInfo.valid_rows === 0 || importing">
            <el-icon><upload /></el-icon>
            开始导入
          </el-button>
          <el-button size="large" @click="clearFile" :disabled="importing">
            清除文件
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 导入进度 -->
    <el-card v-if="importing || importResult" class="progress-card">
      <template #header>
        <span>导入进度</span>
      </template>

      <div class="progress-content">
        <el-progress
          :percentage="progress.progress"
          :status="progress.status === 'completed' ? 'success' : (progress.status === 'error' ? 'exception' : '')"
          :stroke-width="20"
        />

        <div class="progress-stats">
          <el-statistic title="已导入" :value="progress.imported" />
          <el-statistic title="失败" :value="progress.failed" />
          <el-statistic title="总数" :value="progress.total" />
          <el-statistic title="耗时(秒)" :value="progress.elapsed || 0" />
        </div>

        <el-alert v-if="progress.message" :type="progress.status === 'error' ? 'error' : 'info'" :closable="false">
          {{ progress.message }}
        </el-alert>

        <!-- 导入完成后显示错误详情 -->
        <div v-if="importResult && importResult.failed > 0" class="import-errors">
          <el-collapse>
            <el-collapse-item title="查看导入失败详情" name="errors">
              <el-table :data="importResult.errors" stripe max-height="300">
                <el-table-column prop="row" label="行号" width="80" />
                <el-table-column prop="error" label="错误原因" />
              </el-table>
            </el-collapse-item>
          </el-collapse>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled, Upload } from '@element-plus/icons-vue'
import { uploadFile, importData } from '../api'

const uploadRef = ref(null)
const fileInfo = ref(null)
const fileId = ref(null)
const importing = ref(false)
const importResult = ref(null)
const progress = ref({
  progress: 0,
  imported: 0,
  failed: 0,
  total: 0,
  elapsed: 0,
  status: '',
  message: ''
})

const handleFileChange = async (file) => {
  try {
    const result = await uploadFile(file.raw)
    fileId.value = result.file_id
    fileInfo.value = result
    importResult.value = null
    progress.value = {
      progress: 0,
      imported: 0,
      failed: 0,
      total: 0,
      elapsed: 0,
      status: '',
      message: ''
    }
    ElMessage.success(`文件解析完成，共 ${result.valid_rows} 条有效数据`)
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '文件上传失败')
  }
}

const startImport = async () => {
  if (!fileId.value) return

  importing.value = true
  importResult.value = null

  try {
    await importData(fileId.value, (event) => {
      const data = JSON.parse(event.data)
      progress.value = data

      if (data.status === 'completed' || data.status === 'error') {
        importing.value = false
        importResult.value = data

        if (data.status === 'completed') {
          ElMessage.success(`导入完成！成功 ${data.imported} 条，失败 ${data.failed} 条`)
        } else {
          ElMessage.error('导入过程中发生错误')
        }
      }
    })
  } catch (error) {
    importing.value = false
    ElMessage.error('导入请求失败')
  }
}

const clearFile = () => {
  fileInfo.value = null
  fileId.value = null
  importResult.value = null
  progress.value = {
    progress: 0,
    imported: 0,
    failed: 0,
    total: 0,
    elapsed: 0,
    status: '',
    message: ''
  }
}
</script>

<style scoped>
.import-page {
  max-width: 1000px;
  margin: 0 auto;
}

.upload-card, .progress-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.tip {
  font-size: 12px;
  color: #909399;
}

.upload-area {
  width: 100%;
}

.file-info {
  margin-top: 20px;
}

.error-preview {
  margin-top: 15px;
}

.action-buttons {
  margin-top: 20px;
  text-align: center;
}

.progress-content {
  padding: 20px 0;
}

.progress-stats {
  display: flex;
  justify-content: space-around;
  margin-top: 20px;
}

.import-errors {
  margin-top: 15px;
}
</style>