# 门店接口与HR接口代码逻辑文档

## 一、门店接口

### 1. 门店数据模型 (`Store`)

**文件位置**: `backend/app/models/store.py`

```python
class Store(BaseModel):
    """门店表"""
    __tablename__ = 'stores'

    store_id = Column(String(50), nullable=False, unique=True)  # 门店ID（主键）
    store_code = Column(String(20), nullable=True)               # 门店编码
    store_name = Column(String(100), nullable=False)             # 门店名称

    # 区域信息
    area_name = Column(String(50))      # 大区名称
    piece_area = Column(String(50))     # 片区名称
    province = Column(String(50))       # 省份
    city = Column(String(50))           # 城市
    admin_region = Column(String(50))   # 行政区

    # 门店详情
    store_address = Column(String(500))    # 门店地址
    store_longitude = Column(Float)        # 经度
    store_latitude = Column(Float)         # 纬度
    store_level = Column(String(20))       # 门店等级

    # 联系方式
    store_contact = Column(String(50))     # 联系电话
    store_mail = Column(String(100))       # 门店邮箱

    # 其他字段
    company_type = Column(SmallInteger)    # 公司类型：0-热风，1-畹町
    main_status = Column(SmallInteger)     # 主状态：0-待开业，1-正常，2-已开业
    status = Column(SmallInteger)          # 状态：1-有效，0-无效
    region_id = Column(Integer)            # 所属区域ID
```

### 2. 门店数据同步逻辑

**文件位置**: `backend/sync_stores_mysql.py`

#### 接口地址
```
GET http://apiworkwechat.ihotwind.cn/store/api/getStoreBaseInfo?sn=hwapi
```

#### 同步流程

```python
def sync_stores():
    # 1. 调用外部API获取门店数据
    url = "http://apiworkwechat.ihotwind.cn/store/api/getStoreBaseInfo?sn=hwapi"

    # 2. 筛选条件：companyType=1 且 mainStatus=1
    filtered_stores = [
        s for s in rows
        if s.get('companyType') == 1 and s.get('mainStatus') == 1
    ]

    # 3. 遍历处理每条门店数据
    for store_data in filtered_stores:
        # 检查是否已存在（根据store_id）
        existing = db.query(Store).filter(Store.store_id == str(store_id)).first()

        if existing:
            # 更新现有记录
            existing.store_name = store_data.get('storeName', '')
            existing.area_name = store_data.get('areaName', '')
            # ... 更新其他字段
        else:
            # 创建新记录
            new_store = Store(store_id=str(store_id), ...)
            db.add(new_store)

    # 4. 提交事务
    db.commit()
```

#### 字段映射关系

| 接口字段 | 数据库字段 | 说明 |
|---------|-----------|------|
| storeId | store_id | 门店ID |
| storeName | store_name | 门店名称 |
| areaName | area_name | 大区名称 |
| pieceArea | piece_area | 片区名称 |
| province | province | 省份 |
| city | city | 城市 |
| adminRegion | admin_region | 行政区 |
| storeAddress | store_address | 门店地址 |
| storeLongitude | store_longitude | 经度 |
| storeLatitude | store_latitude | 纬度 |
| storeLevel | store_level | 门店等级 |
| storeContact | store_contact | 联系电话 |
| storeMail | store_mail | 门店邮箱 |
| companyType | company_type | 公司类型 |
| mainStatus | main_status | 主状态 |

### 3. 门店相关API接口

**文件位置**: `backend/app/routes/admin.py`

#### 3.1 获取门店列表
```
GET /api/admin/stores
```
**参数**:
- `page`: 页码（默认1）
- `page_size`: 每页条数（默认20）
- `region_id`: 区域ID（可选）
- `keyword`: 搜索关键词（可选）

#### 3.2 创建门店
```
POST /api/admin/stores
```
**请求体**:
```json
{
    "store_code": "S001",
    "store_name": "门店名称",
    "region_id": 1
}
```

#### 3.3 获取门店筛选选项
```
GET /api/admin/store-filters
```
**返回**: 大区、片区、城市列表（排除电商）

#### 3.4 按条件筛选门店
```
GET /api/admin/stores/by-filter
```
**参数**:
- `area_name`: 大区名称
- `piece_area`: 片区名称
- `city`: 城市
- `keyword`: 搜索关键词

#### 3.5 根据ID列表获取门店
```
POST /api/admin/stores/by-ids
```
**请求体**:
```json
{
    "store_ids": ["S001", "S002"]
}
```

---

## 二、HR接口

### 1. 员工数据模型 (`Employee`)

**文件位置**: `backend/app/models/employee.py`

```python
class Employee(BaseModel):
    """员工表"""
    __tablename__ = 'employees'

    employee_no = Column(String(20), nullable=False, unique=True)  # 工号
    name = Column(String(50), nullable=False)                      # 姓名
    post_name = Column(String(50))                                 # 职位
    store_id = Column(Integer, ForeignKey('stores.id'))            # 所属门店ID
    status = Column(SmallInteger, default=1)                       # 状态：1-在职，0-离职
    hire_date = Column(Date)                                       # 入职日期
    last_sync_at = Column(String(50))                              # 最后同步时间

    # 关联关系
    store = relationship("Store", back_populates="employees")
```

### 2. HR接口同步逻辑

**文件位置**: `backend/sync_employees.py`

#### 接口地址
```
POST https://auth.ihotwind.cn/auth/open/findWdhrEmp
```

#### 请求格式
```json
{
    "pageNo": 1,
    "pageSize": 100,
    "query": {
        "orgName": "门店名称"
    }
}
```

#### 同步流程

```python
def sync_employees():
    # 1. 清空现有员工数据
    db.query(Employee).delete()
    db.commit()

    # 2. 获取所有有效门店（排除电商）
    stores = db.query(Store).filter(
        Store.status == 1,
        Store.area_name != '电商'
    ).all()

    # 3. 遍历每个门店，获取员工数据
    for store in stores:
        result = fetch_employees_by_store(store.store_name)

        # 4. 处理员工数据
        for emp_data in employee_list:
            emp_no = emp_data.get('empNo')
            emp_name = emp_data.get('empName')
            post_name = emp_data.get('postName', '')

            # HR接口返回的所有人员均为在职
            status = 1

            # 存储到字典中（避免重复工号）
            all_employees[emp_no] = {
                'name': emp_name,
                'post_name': post_name,
                'store_id': store.id,
                'status': status
            }

        # 避免请求过快
        time.sleep(0.15)

    # 5. 批量写入数据库
    for emp_no, emp_info in all_employees.items():
        new_emp = Employee(
            employee_no=emp_no,
            name=emp_info['name'],
            post_name=emp_info['post_name'],
            store_id=emp_info['store_id'],
            status=emp_info['status'],
            last_sync_at=datetime.now().isoformat()
        )
        db.add(new_emp)

    # 6. 提交事务
    db.commit()
```

#### 字段映射关系

| 接口字段 | 数据库字段 | 说明 |
|---------|-----------|------|
| empNo | employee_no | 工号 |
| empName | name | 姓名 |
| postName | post_name | 职位 |
| orgName | store_id | 通过门店名称关联门店ID |
| - | status | HR接口返回的人员均为在职(1) |

### 3. HR服务层

**文件位置**: `backend/app/services/hr_service.py`

```python
class HRService:
    """HR系统对接服务"""

    def __init__(self):
        self.api_url = settings.HR_API_URL
        self.api_key = settings.HR_API_KEY

    async def fetch_employees(self) -> tuple[bool, List[dict], str]:
        """从HR系统获取员工数据"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.api_url}/employees",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30
            )
            return True, response.json().get("data", []), ""

    async def sync_employees(self, db: AsyncSession) -> HRSyncLog:
        """同步员工数据

        处理逻辑：
        - 新增员工：创建记录，分配权限
        - 调店员工：更新门店，重新分配权限
        - 离职员工：更新状态
        """
        # 获取HR数据
        success, employees_data, error = await self.fetch_employees()

        for emp_data in employees_data:
            employee_no = emp_data.get("employee_no")
            name = emp_data.get("name")
            store_code = emp_data.get("store_code")
            status = emp_data.get("status", 1)

            if status == 0:
                # 离职员工处理
                employee.status = 0
                sync_log.resign_count += 1
            elif employee:
                # 已有员工，检查是否调店
                if employee.store_id != store_id:
                    employee.store_id = store_id
                    sync_log.transfer_count += 1
            else:
                # 新员工
                employee = Employee(...)
                sync_log.new_count += 1
                # 为新员工分配权限
                await TaskService.assign_permission_to_new_employee(db, employee)
```

### 4. 员工相关API接口

**文件位置**: `backend/app/routes/admin.py`

#### 4.1 获取员工列表
```
GET /api/admin/employees
```
**参数**:
- `page`: 页码
- `page_size`: 每页条数
- `store_id`: 门店ID（可选）
- `keyword`: 搜索关键词（可选）

**返回**: 员工列表及所属门店信息

#### 4.2 触发HR同步
```
POST /api/admin/hr-sync
```

---

## 三、配置说明

**文件位置**: `backend/app/config.py`

```python
class Settings(BaseSettings):
    # HR系统配置
    HR_API_URL: Optional[str] = None      # HR接口地址
    HR_API_KEY: Optional[str] = None      # HR接口密钥
    HR_API_SECRET: Optional[str] = None   # HR接口密钥
    HR_SYNC_CRON: str = "0 2 * * *"       # HR同步定时任务（默认凌晨2点）
```

---

## 四、数据关系图

```
Region (区域)
    └── Store (门店) ──────────┐
         ├── area_name         │
         ├── piece_area        │
         ├── city              │
         └── employees ────────┤
                              │
         Employee (员工) ◄─────┘
              ├── employee_no (工号)
              ├── name (姓名)
              ├── post_name (职位)
              ├── store_id (外键 -> Store)
              └── status (在职/离职)
```

---

## 五、注意事项

1. **门店同步**: 只同步 `companyType=1` 且 `mainStatus=1` 的门店
2. **员工同步**: 排除电商门店的员工，HR接口返回的所有人员均为在职状态
3. **去重处理**: 员工同步时使用字典按工号去重，避免重复记录
4. **请求频率**: 员工同步时每次请求间隔0.15秒，避免对HR接口造成压力
5. **批量提交**: 员工数据每500条提交一次，提高性能