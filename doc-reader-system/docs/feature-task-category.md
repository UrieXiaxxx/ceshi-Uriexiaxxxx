# 任务分类功能需求文档

**版本**: V1.0.0
**创建日期**: 2026-03-11
**功能状态**: 已实现

---

## 一、功能概述

### 1.1 需求背景
企业下发的文件类型多样，包括公司制度、产品培训资料、活动通知等。为了便于管理和查询，需要对任务进行分类管理，确保任务分类与文件分类一致。

### 1.2 功能目标
- 任务支持分类管理
- 创建任务时必须选择分类
- 任务分类与文件分类关联
- 门店端支持按分类筛选任务

---

## 二、功能详细设计

### 2.1 任务分类定义

| 分类编码 | 分类名称 | 说明 |
|----------|----------|------|
| company_policy | 公司制度 | 公司规章制度、政策文件 |
| product_training | 产品培训 | 产品知识、培训资料 |
| activity_notice | 活动通知 | 促销活动、营销通知 |

### 2.2 管理员端功能

#### 2.2.1 任务创建流程
1. 选择任务分类（必填）
2. 根据分类筛选可选文件
3. 选择关联文件
4. 填写其他信息并创建

**业务规则**：
- 必须先选择任务分类
- 关联文件列表只显示与任务分类相同的文件
- 文件分类与任务分类必须一致

#### 2.2.2 任务列表
- 新增任务分类列
- 新增任务分类筛选下拉框
- 支持按分类查询

### 2.3 门店端功能

#### 2.3.1 我的任务列表
- 新增任务分类列
- 新增任务分类筛选下拉框
- 分类显示为标签样式

---

## 三、数据库设计

### 3.1 tasks 表新增字段

| 字段名 | 类型 | 说明 |
|--------|------|------|
| category | VARCHAR(50) | 任务分类 |

### 3.2 字段约束
- 非空约束
- 可选值：company_policy, product_training, activity_notice

---

## 四、接口设计

### 4.1 创建任务接口
```
POST /api/tasks
```

**请求参数**：
```json
{
  "name": "任务名称",
  "category": "company_policy",
  "file_id": 1,
  "deadline": "2026-03-20T00:00:00Z",
  "scope_type": "all",
  "scope_data": []
}
```

**分类验证**：
- 分类必须为有效值
- 文件分类必须与任务分类一致

### 4.2 任务列表接口
```
GET /api/tasks?category=company_policy
```

**新增筛选参数**：
- category: 按分类筛选

### 4.3 按分类获取文件接口
```
GET /api/tasks/files/by-category?category=company_policy
```

**说明**：新建任务时，根据选择的分类获取可选文件列表。

---

## 五、前端实现

### 5.1 任务管理页面 (Tasks.vue)

#### 新建任务对话框
```vue
<el-form-item label="任务分类" prop="category">
  <el-select v-model="createForm.category" @change="handleCategoryChange">
    <el-option label="公司制度" value="company_policy" />
    <el-option label="产品培训" value="product_training" />
    <el-option label="活动通知" value="activity_notice" />
  </el-select>
</el-form-item>

<el-form-item label="关联文件" prop="file_id">
  <el-select v-model="createForm.file_id" :disabled="!createForm.category">
    <el-option v-for="file in fileList" :key="file.id" :label="file.name" :value="file.id" />
  </el-select>
</el-form-item>
```

#### 分类变更处理
```javascript
const handleCategoryChange = () => {
  createForm.file_id = null  // 清空已选文件
  loadFiles()  // 重新加载文件列表
}

const loadFiles = async () => {
  if (!createForm.category) {
    fileList.value = []
    return
  }
  const res = await getFileList({
    page: 1,
    page_size: 100,
    status: 1,
    category: createForm.category
  })
  fileList.value = res.items || []
}
```

### 5.2 我的任务页面 (MyTasks.vue)

#### 分类筛选
```vue
<el-select v-model="filters.category" placeholder="任务分类" clearable @change="loadData">
  <el-option label="公司制度" value="company_policy" />
  <el-option label="产品培训" value="product_training" />
  <el-option label="活动通知" value="activity_notice" />
</el-select>
```

#### 分类显示
```vue
<el-table-column prop="category" label="任务分类" width="120">
  <template #default="{ row }">
    <el-tag :type="getCategoryType(row.category)">
      {{ getCategoryText(row.category) }}
    </el-tag>
  </template>
</el-table-column>
```

---

## 六、测试用例

### 6.1 功能测试

| 测试项 | 测试步骤 | 预期结果 |
|--------|----------|----------|
| 分类必填 | 不选择分类直接提交 | 提示"请选择任务分类" |
| 文件筛选 | 选择"公司制度"分类 | 文件列表只显示公司制度分类的文件 |
| 分类一致性 | 选择分类A，选择分类B的文件 | 提示"文件分类与任务分类不一致" |
| 列表筛选 | 选择"产品培训"分类 | 只显示产品培训分类的任务 |

### 6.2 边界测试

| 测试项 | 测试步骤 | 预期结果 |
|--------|----------|----------|
| 无文件分类 | 某分类下无文件 | 文件下拉框为空 |
| 清空分类 | 已选文件后清空分类 | 文件下拉框禁用并清空 |

---

## 七、实现状态

| 功能项 | 状态 | 完成日期 |
|--------|------|----------|
| 数据库字段添加 | ✅ 已完成 | 2026-03-11 |
| 后端分类验证 | ✅ 已完成 | 2026-03-11 |
| 管理员端创建流程 | ✅ 已完成 | 2026-03-11 |
| 管理员端列表筛选 | ✅ 已完成 | 2026-03-11 |
| 门店端列表筛选 | ✅ 已完成 | 2026-03-11 |
| 文件按分类筛选接口 | ✅ 已完成 | 2026-03-11 |

---

## 八、变更记录

| 版本 | 日期 | 变更内容 |
|------|------|----------|
| V1.0.0 | 2026-03-11 | 初始版本 |