<template>
  <div class="login-container">
    <div class="login-box">
      <h2 class="title">门店文件阅读系统</h2>

      <!-- 登录方式切换 -->
      <div class="login-tabs">
        <span
          :class="['tab', { active: loginMode === 'password' }]"
          @click="loginMode = 'password'"
        >密码登录</span>
        <span
          :class="['tab', { active: loginMode === 'code' }]"
          @click="loginMode = 'code'"
        >验证码登录</span>
      </div>

      <!-- 密码登录表单 -->
      <el-form
        v-if="loginMode === 'password'"
        :model="passwordForm"
        :rules="passwordRules"
        ref="passwordFormRef"
        label-width="0"
      >
        <el-form-item prop="username">
          <el-input
            v-model="passwordForm.username"
            placeholder="请输入账号"
            prefix-icon="User"
            size="large"
          />
        </el-form-item>
        <el-form-item prop="password">
          <el-input
            v-model="passwordForm.password"
            type="password"
            placeholder="请输入密码"
            prefix-icon="Lock"
            size="large"
            show-password
            @keyup.enter="handlePasswordLogin"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            style="width: 100%"
            :loading="loading"
            @click="handlePasswordLogin"
          >
            登录
          </el-button>
        </el-form-item>
      </el-form>

      <!-- 验证码登录表单 -->
      <el-form
        v-if="loginMode === 'code'"
        :model="codeForm"
        :rules="codeRules"
        ref="codeFormRef"
        label-width="0"
      >
        <el-form-item prop="emp_no">
          <el-input
            v-model="codeForm.emp_no"
            placeholder="请输入工号"
            prefix-icon="User"
            size="large"
          />
        </el-form-item>
        <el-form-item prop="code">
          <div style="display: flex; gap: 10px;">
            <el-input
              v-model="codeForm.code"
              placeholder="请输入验证码"
              prefix-icon="Key"
              size="large"
              maxlength="6"
              @keyup.enter="handleCodeLogin"
            />
            <el-button
              type="primary"
              size="large"
              :disabled="countdown > 0"
              :loading="sendingCode"
              @click="handleSendCode"
              style="width: 120px;"
            >
              {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
            </el-button>
          </div>
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            style="width: 100%"
            :loading="loading"
            @click="handleCodeLogin"
          >
            登录
          </el-button>
        </el-form-item>
      </el-form>

      <div class="login-tip">
        {{ loginMode === 'password' ? '管理员使用账号密码登录' : '员工使用工号验证码登录' }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { login, sendCode, verifyCode } from '@/api/auth'

const router = useRouter()
const passwordFormRef = ref(null)
const codeFormRef = ref(null)
const loading = ref(false)
const sendingCode = ref(false)
const countdown = ref(0)
const loginMode = ref('password')

const passwordForm = reactive({
  username: '',
  password: ''
})

const codeForm = reactive({
  emp_no: '',
  code: '',
  msg_id: ''
})

const passwordRules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const codeRules = {
  emp_no: [{ required: true, message: '请输入工号', trigger: 'blur' }],
  code: [{ required: true, message: '请输入验证码', trigger: 'blur' }]
}

const saveUserInfo = (res) => {
  localStorage.setItem('token', res.access_token)
  localStorage.setItem('user', JSON.stringify({
    id: res.user_info.id,
    username: res.user_info.username || res.user_info.employee_no,
    name: res.user_info.name,
    role: res.user_type
  }))
}

const handlePasswordLogin = async () => {
  const valid = await passwordFormRef.value.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    const res = await login(passwordForm)
    saveUserInfo(res)
    ElMessage.success('登录成功')
    router.push('/')
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}

const handleSendCode = async () => {
  if (!codeForm.emp_no) {
    ElMessage.warning('请先输入工号')
    return
  }

  sendingCode.value = true
  try {
    const res = await sendCode({ emp_no: codeForm.emp_no })
    codeForm.msg_id = res.msg_id
    ElMessage.success('验证码已发送')

    // 开始倒计时
    countdown.value = 60
    const timer = setInterval(() => {
      countdown.value--
      if (countdown.value <= 0) {
        clearInterval(timer)
      }
    }, 1000)
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    sendingCode.value = false
  }
}

const handleCodeLogin = async () => {
  const valid = await codeFormRef.value.validate().catch(() => false)
  if (!valid) return

  if (!codeForm.msg_id) {
    ElMessage.warning('请先获取验证码')
    return
  }

  loading.value = true
  try {
    const res = await verifyCode({
      emp_no: codeForm.emp_no,
      code: codeForm.code,
      msg_id: codeForm.msg_id
    })
    saveUserInfo(res)
    ElMessage.success('登录成功')
    router.push('/')
  } catch (error) {
    // 错误已在拦截器中处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  height: 100vh;
  display: flex;
  justify-content: center;
  align-items: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.login-box {
  width: 420px;
  padding: 40px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.title {
  text-align: center;
  margin-bottom: 20px;
  color: #303133;
  font-size: 24px;
}

.login-tabs {
  display: flex;
  justify-content: center;
  margin-bottom: 30px;
  border-bottom: 1px solid #e4e7ed;
}

.login-tabs .tab {
  padding: 10px 20px;
  cursor: pointer;
  color: #606266;
  font-size: 14px;
  position: relative;
  bottom: -1px;
  border-bottom: 2px solid transparent;
  transition: all 0.3s;
}

.login-tabs .tab.active {
  color: #409eff;
  border-bottom-color: #409eff;
}

.login-tabs .tab:hover {
  color: #409eff;
}

.login-tip {
  text-align: center;
  color: #909399;
  font-size: 12px;
  margin-top: 20px;
}
</style>