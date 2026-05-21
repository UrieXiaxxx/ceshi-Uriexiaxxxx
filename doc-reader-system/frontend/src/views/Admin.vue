<template>
  <div class="page-card">
    <el-tabs v-model="activeTab">
      <el-tab-pane label="管理员管理" name="admins">
        <el-button type="primary" style="margin-bottom: 15px;" @click="handleAddAdmin">新增管理员</el-button>
        <el-table :data="adminList" v-loading="loading">
          <el-table-column prop="username" label="账号" />
          <el-table-column prop="name" label="姓名" />
          <el-table-column prop="department" label="部门" />
          <el-table-column prop="status" label="状态" width="80">
            <template #default="{ row }">
              <el-tag :type="row.status === 1 ? 'success' : 'danger'">{{ row.status === 1 ? '有效' : '禁用' }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button type="danger" text size="small" @click="handleDeleteAdmin(row)">禁用</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="门店管理" name="stores">
        <el-table :data="storeList" v-loading="storeLoading">
          <el-table-column prop="store_code" label="门店编码" width="120" />
          <el-table-column prop="store_name" label="门店名称" />
          <el-table-column prop="area_name" label="大区" width="100" />
          <el-table-column prop="piece_area" label="片区" width="100" />
          <el-table-column prop="city" label="城市" width="100" />
          <el-table-column prop="status" label="状态" width="80">
            <template #default="{ row }">
              <el-tag :type="row.status === 1 ? 'success' : 'danger'">{{ row.status === 1 ? '正常' : '关闭' }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination
          v-model:current-page="storePagination.page"
          v-model:page-size="storePagination.pageSize"
          :total="storePagination.total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          style="margin-top: 15px; justify-content: flex-end;"
          @change="loadStores"
        />
      </el-tab-pane>

      <el-tab-pane label="员工管理" name="employees">
        <el-table :data="employeeList" v-loading="employeeLoading">
          <el-table-column prop="employee_no" label="工号" width="100" />
          <el-table-column prop="name" label="姓名" width="100" />
          <el-table-column prop="post_name" label="职位" width="100" />
          <el-table-column prop="store_name" label="所属门店" />
          <el-table-column prop="area_name" label="大区" width="100" />
          <el-table-column prop="piece_area" label="片区" width="100" />
          <el-table-column prop="city" label="城市" width="100" />
          <el-table-column prop="status" label="状态" width="80">
            <template #default="{ row }">
              <el-tag :type="row.status === 1 ? 'success' : 'danger'">{{ row.status === 1 ? '在职' : '离职' }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination
          v-model:current-page="employeePagination.page"
          v-model:page-size="employeePagination.pageSize"
          :total="employeePagination.total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          style="margin-top: 15px; justify-content: flex-end;"
          @change="loadEmployees"
        />
      </el-tab-pane>
    </el-tabs>

    <!-- 新增管理员对话框 -->
    <el-dialog v-model="adminDialogVisible" title="新增管理员" width="400px">
      <el-form :model="adminForm" :rules="adminRules" ref="adminFormRef" label-width="80px">
        <el-form-item label="账号" prop="username"><el-input v-model="adminForm.username" placeholder="请输入授权中心账号" /></el-form-item>
        <el-form-item label="姓名" prop="name"><el-input v-model="adminForm.name" placeholder="请输入姓名" /></el-form-item>
        <el-form-item label="部门"><el-input v-model="adminForm.department" placeholder="请输入部门" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="adminDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitAddAdmin">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getAdminList, createAdmin, deleteAdmin, getStoreList, getEmployeeList } from '@/api/admin'

const activeTab = ref('admins')
const adminList = ref([])
const storeList = ref([])
const employeeList = ref([])
const loading = ref(false)
const storeLoading = ref(false)
const employeeLoading = ref(false)
const adminDialogVisible = ref(false)
const adminFormRef = ref(null)
const submitting = ref(false)
const adminForm = reactive({ username: '', name: '', department: '' })
const adminRules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }]
}

const storePagination = reactive({ page: 1, pageSize: 20, total: 0 })
const employeePagination = reactive({ page: 1, pageSize: 20, total: 0 })

const loadAdmins = async () => {
  loading.value = true
  try {
    const res = await getAdminList({ page: 1, page_size: 100 })
    adminList.value = res.items || []
  } catch (error) {
    console.error('加载管理员失败:', error)
  } finally {
    loading.value = false
  }
}

const loadStores = async () => {
  storeLoading.value = true
  try {
    const res = await getStoreList({ page: storePagination.page, page_size: storePagination.pageSize })
    storeList.value = res.items || []
    storePagination.total = res.total || 0
  } catch (error) {
    console.error('加载门店失败:', error)
  } finally {
    storeLoading.value = false
  }
}

const loadEmployees = async () => {
  employeeLoading.value = true
  try {
    const res = await getEmployeeList({ page: employeePagination.page, page_size: employeePagination.pageSize })
    employeeList.value = res.items || []
    employeePagination.total = res.total || 0
  } catch (error) {
    console.error('加载员工失败:', error)
  } finally {
    employeeLoading.value = false
  }
}

const handleAddAdmin = () => {
  adminForm.username = ''
  adminForm.name = ''
  adminForm.department = ''
  adminDialogVisible.value = true
}

const submitAddAdmin = async () => {
  const valid = await adminFormRef.value.validate().catch(() => false)
  if (!valid) return
  submitting.value = true
  try {
    await createAdmin(adminForm)
    ElMessage.success('授权成功')
    adminDialogVisible.value = false
    loadAdmins()
  } catch (error) {
    console.error('授权失败:', error)
  } finally {
    submitting.value = false
  }
}

const handleDeleteAdmin = (row) => {
  ElMessageBox.confirm('确定要禁用该管理员吗？', '提示', { type: 'warning' }).then(async () => {
    try {
      await deleteAdmin(row.id)
      ElMessage.success('禁用成功')
      loadAdmins()
    } catch (error) {
      console.error('禁用失败:', error)
    }
  })
}

watch(activeTab, (val) => {
  if (val === 'stores') loadStores()
  else if (val === 'employees') loadEmployees()
})

onMounted(() => loadAdmins())
</script>