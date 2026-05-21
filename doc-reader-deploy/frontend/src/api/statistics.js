/**
 * 统计分析 API - 阅读率报表
 */
import request from './request'

// 获取概览数据
export function getOverview() {
  return request.get('/statistics/overview')
}

// 获取筛选选项
export function getFilterOptions() {
  return request.get('/statistics/filter-options')
}

// 任务维度报表
export function getStatsByTask(params) {
  return request.get('/statistics/by-task', { params })
}

export function exportStatsByTask(params) {
  return request.get('/statistics/by-task/export', { params, responseType: 'blob' })
}

// 门店维度报表
export function getStatsByStore(params) {
  return request.get('/statistics/by-store', { params })
}

export function exportStatsByStore(params) {
  return request.get('/statistics/by-store/export', { params, responseType: 'blob' })
}

// 片区维度报表
export function getStatsByPiece(params) {
  return request.get('/statistics/by-piece', { params })
}

export function exportStatsByPiece(params) {
  return request.get('/statistics/by-piece/export', { params, responseType: 'blob' })
}

// 大区维度报表
export function getStatsByArea(params) {
  return request.get('/statistics/by-area', { params })
}

export function exportStatsByArea(params) {
  return request.get('/statistics/by-area/export', { params, responseType: 'blob' })
}

// 时间维度报表
export function getStatsByTime(params) {
  return request.get('/statistics/by-time', { params })
}

export function exportStatsByTime(params) {
  return request.get('/statistics/by-time/export', { params, responseType: 'blob' })
}