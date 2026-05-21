"""
Excel/CSV 文件解析器
"""
import pandas as pd
import os
from typing import List, Dict, Tuple, Optional
from datetime import datetime


# 字段映射：中文列名 -> 英文数据库字段名
FIELD_MAPPING = {
    '付款单号': 'payment_no',
    '付款公司': 'payer_company',
    '采购公司编码': 'purchaser_company_code',
    '供应商GID': 'supplier_gid',
    '供应商代码': 'supplier_code',
    '供应商名称': 'supplier_name',
    '付款时间': 'payment_time',
    '付款总额': 'total_payment_amount',
    '商品代码': 'product_code',
    '商品名称': 'product_name',
    '大类代码': 'major_category_code',
    '大类名称': 'major_category_name',
    '中类代码': 'medium_category_code',
    '中类名称': 'medium_category_name',
    '小类代码': 'minor_category_code',
    '小类名称': 'minor_category_name',
    '发票号': 'invoice_no',
    '业务单据类型': 'document_type',
    '业务单号': 'document_no',
    '数量': 'quantity',
    '箱规': 'box_spec',
    '单价': 'unit_price',
    '含税成本金额': 'cost_amount_with_tax',
    '不含税成本金额': 'cost_amount_without_tax',
    '成本税额': 'cost_tax_amount',
    '税率': 'tax_rate',
    '发票金额': 'invoice_amount',
    '发票税额': 'invoice_tax_amount',
    '来源对账单号': 'source_statement_no',
    '来源对账类型': 'source_statement_type',
}

# 必填字段
REQUIRED_FIELDS = ['付款单号']


def parse_file(file_path: str) -> Tuple[List[Dict], List[Dict]]:
    """
    解析 Excel 或 CSV 文件
    返回: (有效数据列表, 错误数据列表)
    """
    # 判断文件类型
    ext = os.path.splitext(file_path)[1].lower()

    try:
        if ext in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path, dtype=str)
        elif ext == '.csv':
            df = pd.read_csv(file_path, dtype=str, encoding='utf-8-sig')
        else:
            return [], [{'row': 0, 'error': f'不支持的文件格式: {ext}'}]
    except Exception as e:
        return [], [{'row': 0, 'error': f'文件读取失败: {str(e)}'}]

    # 清理列名（去除空格、换行等）
    df.columns = df.columns.str.strip()

    # 检查列名映射
    unmapped_columns = []
    mapped_columns = {}
    for col in df.columns:
        if col in FIELD_MAPPING:
            mapped_columns[col] = FIELD_MAPPING[col]
        else:
            unmapped_columns.append(col)

    # 重命名列
    df = df.rename(columns=mapped_columns)

    # 处理数据
    valid_rows = []
    error_rows = []

    for idx, row in df.iterrows():
        row_num = idx + 2  # Excel 行号从 2 开始（第 1 行是标题）

        # 转换为字典，处理空值
        row_dict = {}
        for field in FIELD_MAPPING.values():
            value = row.get(field)
            if pd.isna(value) or value == '' or value is None:
                row_dict[field] = None
            else:
                row_dict[field] = str(value).strip()

        # 校验必填字段
        errors = []
        for req_field in REQUIRED_FIELDS:
            eng_field = FIELD_MAPPING.get(req_field, req_field)
            if not row_dict.get(eng_field):
                errors.append(f'{req_field}为空')

        # 数据类型转换
        try:
            # 付款时间
            if row_dict.get('payment_time'):
                try:
                    row_dict['payment_time'] = pd.to_datetime(row_dict['payment_time']).to_pydatetime()
                except:
                    errors.append('付款时间格式错误')

            # 数值字段转换
            numeric_fields = [
                'total_payment_amount', 'quantity', 'unit_price',
                'cost_amount_with_tax', 'cost_amount_without_tax',
                'cost_tax_amount', 'tax_rate', 'invoice_amount', 'invoice_tax_amount'
            ]
            for field in numeric_fields:
                if row_dict.get(field):
                    try:
                        row_dict[field] = float(row_dict[field])
                    except:
                        errors.append(f'{field}数值格式错误')

        except Exception as e:
            errors.append(f'数据转换错误: {str(e)}')

        if errors:
            error_rows.append({
                'row': row_num,
                'data': row_dict,
                'errors': errors
            })
        else:
            valid_rows.append(row_dict)

    return valid_rows, error_rows


def get_file_info(file_path: str) -> Dict:
    """获取文件基本信息"""
    ext = os.path.splitext(file_path)[1].lower()

    try:
        if ext in ['.xlsx', '.xls']:
            df = pd.read_excel(file_path, dtype=str)
        else:
            df = pd.read_csv(file_path, dtype=str, encoding='utf-8-sig')

        return {
            'total_rows': len(df),
            'columns': list(df.columns),
            'file_size': os.path.getsize(file_path),
            'file_type': ext
        }
    except Exception as e:
        return {
            'error': str(e)
        }