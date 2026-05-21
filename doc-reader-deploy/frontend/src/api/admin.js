/**
 * 系统管理 API
 */
import request from './request'

// ========== 管理员管理 ==========
export function getAdminList(params) {
  return request.get('/admin/admins', { params })
}

export function createAdmin(data) {
  return request.post('/admin/admins', data)
}

export function deleteAdmin(id) {
  return request.delete(`/admin/admins/${id}`)
}

// ========== 门店管理 ==========
export function getStoreList(params) {
  return request.get('/admin/stores', { params })
}

export function createStore(data) {
  return request.post('/admin/stores', data)
}

// 获取门店筛选选项
export function getStoreFilters() {
  return request.get('/admin/store-filters')
}

// 按筛选条件获取门店列表
export function getStoresByFilter(params) {
  return request.get('/admin/stores/by-filter', { params })
}

// 根据门店ID列表获取门店信息
export function getStoresByIds(storeIds) {
  return request.post('/admin/stores/by-ids', { store_ids: storeIds })
}

// ========== 区域管理 ==========
export function getRegionTree() {
  return request.get('/admin/regions')
}

// ========== 员工管理 ==========
export function getEmployeeList(params) {
  return request.get('/admin/employees', { params })
}

// ========== HR同步 ==========
export function triggerHrSync() {
  return request.post('/admin/hr-sync')
}