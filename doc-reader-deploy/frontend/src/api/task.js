/**
 * 任务管理 API
 */
import request from './request'

// 获取任务列表
export function getTaskList(params) {
  return request.get('/tasks', { params })
}

// 创建任务
export function createTask(data) {
  return request.post('/tasks', data)
}

// 获取任务详情
export function getTaskDetail(id) {
  return request.get(`/tasks/${id}`)
}

// 下发任务
export function publishTask(id) {
  return request.post(`/tasks/${id}/publish`)
}

// 撤回任务
export function revokeTask(id, reason) {
  return request.post(`/tasks/${id}/revoke`, { reason })
}

// 获取任务门店明细
export function getTaskStores(id, params) {
  return request.get(`/tasks/${id}/stores`, { params })
}

// 导出任务门店明细Excel
export function exportTaskStores(id, params) {
  return request.get(`/tasks/${id}/stores/export`, { params, responseType: 'blob' })
}