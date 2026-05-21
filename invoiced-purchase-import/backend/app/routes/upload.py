"""
导入相关路由
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from fastapi.responses import StreamingResponse
import os
import uuid
import json
from typing import Dict

from app.config import settings
from app.utils.parser import parse_file, get_file_info
from app.services.importer import BatchImporter, get_preview_data

router = APIRouter()

# 存储解析后的数据（临时）
parsed_data_store: Dict[str, dict] = {}


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """上传并解析文件"""
    # 检查文件扩展名
    ext = os.path.splitext(file.filename)[1].lower().replace('.', '')
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式，仅支持: {settings.ALLOWED_EXTENSIONS}")

    # 检查文件大小
    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"文件过大，最大支持 {settings.MAX_FILE_SIZE // 1024 // 1024}MB")

    # 保存临时文件
    file_id = str(uuid.uuid4())
    temp_path = os.path.join(settings.UPLOAD_PATH, f"{file_id}_{file.filename}")

    os.makedirs(settings.UPLOAD_PATH, exist_ok=True)
    with open(temp_path, 'wb') as f:
        f.write(content)

    # 解析文件
    valid_rows, error_rows = parse_file(temp_path)
    file_info = get_file_info(temp_path)

    # 存储解析结果
    parsed_data_store[file_id] = {
        'valid_rows': valid_rows,
        'error_rows': error_rows,
        'file_info': file_info,
        'file_path': temp_path,
        'filename': file.filename
    }

    return {
        'file_id': file_id,
        'filename': file.filename,
        'total_rows': len(valid_rows) + len(error_rows),
        'valid_rows': len(valid_rows),
        'error_rows': len(error_rows),
        'error_preview': error_rows[:10],  # 预览前10条错误
        'columns': file_info.get('columns', [])
    }


@router.get("/import/{file_id}")
async def import_data(file_id: str):
    """导入数据（SSE 流式响应）"""

    if file_id not in parsed_data_store:
        raise HTTPException(status_code=404, detail="文件未找到或已过期")

    data = parsed_data_store[file_id]['valid_rows']

    # SSE 流式响应
    async def generate_progress():
        importer = BatchImporter()
        for progress_info in importer.import_data(data):
            yield f"data: {json.dumps(progress_info, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate_progress(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@router.get("/preview")
async def preview_imported_data(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0)
):
    """预览已导入的数据"""
    return get_preview_data(limit, offset)


@router.delete("/file/{file_id}")
async def delete_file(file_id: str):
    """删除临时文件"""
    if file_id in parsed_data_store:
        file_path = parsed_data_store[file_id]['file_path']
        if os.path.exists(file_path):
            os.remove(file_path)
        del parsed_data_store[file_id]
        return {"message": "文件已删除"}
    return {"message": "文件不存在"}


@router.get("/errors/{file_id}")
async def get_parse_errors(file_id: str):
    """获取解析错误详情"""
    if file_id not in parsed_data_store:
        raise HTTPException(status_code=404, detail="文件未找到或已过期")

    return {
        'errors': parsed_data_store[file_id]['error_rows'],
        'total': len(parsed_data_store[file_id]['error_rows'])
    }