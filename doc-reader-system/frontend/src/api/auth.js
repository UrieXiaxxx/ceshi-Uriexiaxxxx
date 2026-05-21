/**
 * 认证相关 API
 */
import request from './request'

// 登录
export function login(data) {
  return request.post('/auth/login', data)
}

// 获取当前用户信息
export function getCurrentUser() {
  return request.get('/auth/me')
}

// 退出登录
export function logout() {
  return request.post('/auth/logout')
}

// 发送验证码
export function sendCode(data) {
  return request.post('/auth/send-code', data)
}

// 验证码登录
export function verifyCode(data) {
  return request.post('/auth/verify-code', data)
}