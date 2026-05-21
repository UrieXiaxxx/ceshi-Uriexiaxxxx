/**
 * 文件管理 API
 */
import request from './request'

// 获取文件列表
export function getFileList(params) {
  return request.get('/files', { params })
}

// 上传文件
export function uploadFile(formData, onProgress) {
  return request.post('/files/upload', formData, {
    onUploadProgress: onProgress
  })
}

// 获取文件详情
export function getFileDetail(id) {
  return request.get(`/files/${id}`)
}

// 获取文件下载/预览URL
export function getFileDownloadUrl(id, taskId) {
  const token = localStorage.getItem('token')
  let url = `/api/files/${id}/download?token=${token}`
  if (taskId) {
    url += `&task_id=${taskId}`
  }
  return url
}

// 预览文件（新窗口打开）
export function previewFile(id, taskId) {
  const url = getFileDownloadUrl(id, taskId)
  window.open(url, '_blank')
}

// 下载文件
export function downloadFile(id, filename, taskId) {
  const url = getFileDownloadUrl(id, taskId)
  const link = document.createElement('a')
  link.href = url
  link.download = filename || 'file'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
}

// 作废文件
export function voidFile(id, reason) {
  return request.delete(`/files/${id}`, { params: { reason } })
}