<template>
  <div class="preview-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>数据预览</span>
          <el-button type="primary" @click="fetchData" :loading="loading">刷新数据</el-button>
        </div>
      </template>

      <el-table
        :data="tableData"
        stripe
        v-loading="loading"
        max-height="600"
      >
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="payment_no" label="付款单号" width="150" />
        <el-table-column prop="payer_company" label="付款公司" width="120" />
        <el-table-column prop="purchaser_company_code" label="采购公司编码" width="120" />
        <el-table-column prop="supplier_name" label="供应商" width="150" />
        <el-table-column prop="payment_time" label="付款时间" width="160" />
        <el-table-column prop="total_payment_amount" label="付款总额" width="100">
          <template #default="{ row }">
            {{ formatAmount(row.total_payment_amount) }}
          </template>
        </el-table-column>
        <el-table-column prop="product_code" label="商品代码" width="120" />
        <el-table-column prop="product_name" label="商品名称" width="200" />
        <el-table-column prop="major_category_name" label="大类" width="100" />
        <el-table-column prop="medium_category_name" label="中类" width="100" />
        <el-table-column prop="minor_category_name" label="小类" width="100" />
        <el-table-column prop="invoice_no" label="发票号" width="120" />
        <el-table-column prop="quantity" label="数量" width="80" />
        <el-table-column prop="unit_price" label="单价" width="80">
          <template #default="{ row }">
            {{ formatAmount(row.unit_price) }}
          </template>
        </el-table-column>
        <el-table-column prop="cost_amount_with_tax" label="含税成本" width="100">
          <template #default="{ row }">
            {{ formatAmount(row.cost_amount_with_tax) }}
          </template>
        </el-table-column>
        <el-table-column prop="create_time" label="导入时间" width="160" />
      </el-table>

      <div class="pagination">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[50, 100, 200, 500]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchData"
          @current-change="fetchData"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getPreviewData } from '../api'

const tableData = ref([])
const loading = ref(false)
const currentPage = ref(1)
const pageSize = ref(100)
const total = ref(0)

const formatAmount = (value) => {
  if (!value) return '-'
  return Number(value).toFixed(2)
}

const fetchData = async () => {
  loading.value = true
  try {
    const offset = (currentPage.value - 1) * pageSize.value
    const result = await getPreviewData(pageSize.value, offset)
    tableData.value = result.data
    total.value = result.total
  } catch (error) {
    console.error('获取数据失败:', error)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchData()
})
</script>

<style scoped>
.preview-page {
  max-width: 1400px;
  margin: 0 auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}
</style>