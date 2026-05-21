import axios from 'axios'

const api = axios.create({
  baseURL: '/api/import',
  timeout: 300000
})

/**
 * 上传文件
 */
export async function uploadFile(file) {
  const formData = new FormData()
  formData.append('file', file)

  const response = await api.post('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
  return response.data
}

/**
 * 导入数据（SSE 流式响应）
 */
export function importData(fileId, onProgress) {
  return new Promise((resolve, reject) => {
    const eventSource = new EventSource(`/api/import/import/${fileId}`)

    eventSource.onmessage = (event) => {
      onProgress(event)

      const data = JSON.parse(event.data)
      if (data.status === 'completed' || data.status === 'error') {
        eventSource.close()
        resolve(data)
      }
    }

    eventSource.onerror = (error) => {
      eventSource.close()
      reject(error)
    }
  })
}

/**
 * 获取预览数据
 */
export async function getPreviewData(limit = 100, offset = 0) {
  const response = await api.get('/preview', {
    params: { limit, offset }
  })
  return response.data
}

/**
 * 获取解析错误详情
 */
export async function getParseErrors(fileId) {
  const response = await api.get(`/errors/${fileId}`)
  return response.data
}

/**
 * 删除临时文件
 */
export async function deleteFile(fileId) {
  const response = await api.delete(`/file/${fileId}`)
  return response.data
}