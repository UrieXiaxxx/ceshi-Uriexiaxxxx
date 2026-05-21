"""
批量导入服务
"""
import pymssql
from typing import List, Dict, Generator
from app.config import settings
from app.database import get_connection
import time


class BatchImporter:
    """批量导入器"""

    def __init__(self, batch_size: int = None):
        self.batch_size = batch_size or settings.BATCH_SIZE
        self.total = 0
        self.imported = 0
        self.failed = 0
        self.failed_rows = []
        self.start_time = None

    def import_data(self, data: List[Dict]) -> Generator[Dict, None, None]:
        """
        批量导入数据，返回进度信息
        Yields: 进度字典
        """
        self.total = len(data)
        self.start_time = time.time()

        if self.total == 0:
            yield {
                'progress': 100,
                'imported': 0,
                'failed': 0,
                'status': 'completed',
                'message': '没有数据需要导入'
            }
            return

        conn = get_connection()
        cursor = conn.cursor()

        try:
            # 分批处理
            for i in range(0, len(data), self.batch_size):
                batch = data[i:i + self.batch_size]
                batch_result = self._insert_batch(cursor, batch, i + 1)

                self.imported += batch_result['success']
                self.failed += batch_result['failed']
                self.failed_rows.extend(batch_result['errors'])

                conn.commit()

                # 计算进度
                progress = (self.imported + self.failed) / self.total * 100
                elapsed = time.time() - self.start_time

                yield {
                    'progress': round(progress, 2),
                    'imported': self.imported,
                    'failed': self.failed,
                    'total': self.total,
                    'status': 'processing',
                    'elapsed': round(elapsed, 2),
                    'message': f'正在处理第 {i + 1}-{min(i + self.batch_size, self.total)} 行'
                }

            # 完成
            elapsed = time.time() - self.start_time
            yield {
                'progress': 100,
                'imported': self.imported,
                'failed': self.failed,
                'total': self.total,
                'status': 'completed',
                'elapsed': round(elapsed, 2),
                'errors': self.failed_rows[:50],  # 只返回前50条错误
                'message': '导入完成'
            }

        except Exception as e:
            conn.rollback()
            yield {
                'progress': 0,
                'imported': 0,
                'failed': self.total,
                'status': 'error',
                'message': f'导入失败: {str(e)}'
            }
        finally:
            conn.close()

    def _insert_batch(self, cursor, batch: List[Dict], start_row: int) -> Dict:
        """插入一批数据"""
        result = {'success': 0, 'failed': 0, 'errors': []}

        for idx, row in enumerate(batch):
            try:
                # 构建 INSERT 语句
                columns = [
                    'payment_no', 'payer_company', 'purchaser_company_code',
                    'supplier_gid', 'supplier_code',
                    'supplier_name', 'payment_time', 'total_payment_amount',
                    'product_code', 'product_name', 'major_category_code',
                    'major_category_name', 'medium_category_code', 'medium_category_name',
                    'minor_category_code', 'minor_category_name', 'invoice_no',
                    'document_type', 'document_no', 'quantity', 'box_spec',
                    'unit_price', 'cost_amount_with_tax', 'cost_amount_without_tax',
                    'cost_tax_amount', 'tax_rate', 'invoice_amount', 'invoice_tax_amount',
                    'source_statement_no', 'source_statement_type'
                ]

                values = []
                for col in columns:
                    val = row.get(col)
                    if val is None:
                        values.append('NULL')
                    elif isinstance(val, (int, float)):
                        values.append(str(val))
                    elif isinstance(val, str):
                        # 转义单引号
                        val = val.replace("'", "''")
                        values.append(f"'{val}'")
                    else:
                        values.append(f"'{str(val)}'")

                sql = f"""
                    INSERT INTO invoiced_purchase_detail (
                        {', '.join(columns)}
                    ) VALUES ({', '.join(values)})
                """

                cursor.execute(sql)
                result['success'] += 1

            except Exception as e:
                result['failed'] += 1
                result['errors'].append({
                    'row': start_row + idx,
                    'error': str(e)
                })

        return result


def get_preview_data(limit: int = 100, offset: int = 0) -> Dict:
    """获取已导入数据预览"""
    conn = get_connection()
    cursor = conn.cursor()

    try:
        # 查询总数
        cursor.execute("SELECT COUNT(*) FROM invoiced_purchase_detail")
        total = cursor.fetchone()[0]

        # 查询数据
        columns = [
            'id', 'payment_no', 'payer_company', 'purchaser_company_code',
            'supplier_name', 'payment_time',
            'total_payment_amount', 'product_code', 'product_name',
            'major_category_name', 'medium_category_name', 'minor_category_name',
            'invoice_no', 'quantity', 'unit_price', 'cost_amount_with_tax',
            'create_time'
        ]

        sql = f"""
            SELECT {', '.join(columns)}
            FROM invoiced_purchase_detail
            ORDER BY create_time DESC
            OFFSET {offset} ROWS FETCH NEXT {limit} ROWS ONLY
        """

        cursor.execute(sql)
        rows = cursor.fetchall()

        data = []
        for row in rows:
            data.append({
                'id': row[0],
                'payment_no': row[1],
                'payer_company': row[2],
                'purchaser_company_code': row[3],
                'supplier_name': row[4],
                'payment_time': str(row[5]) if row[5] else None,
                'total_payment_amount': row[6],
                'product_code': row[7],
                'product_name': row[8],
                'major_category_name': row[9],
                'medium_category_name': row[10],
                'minor_category_name': row[11],
                'invoice_no': row[12],
                'quantity': row[13],
                'unit_price': row[14],
                'cost_amount_with_tax': row[15],
                'create_time': str(row[16]) if row[16] else None
            })

        return {
            'total': total,
            'data': data,
            'limit': limit,
            'offset': offset
        }

    finally:
        conn.close()