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
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: onProgress
  })
}

// 获取文件详情
export function getFileDetail(id) {
  return request.get(`/files/${id}`)
}

// 作废文件
export function voidFile(id, reason) {
  return request.delete(`/files/${id}`, { params: { reason } })
}