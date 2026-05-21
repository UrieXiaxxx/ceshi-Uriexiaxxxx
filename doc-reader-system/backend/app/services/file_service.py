"""
文件服务层
"""
import os
import uuid
from datetime import datetime
from typing import Optional
from cryptography.fernet import Fernet

from app.config import settings
from app.models.file import File as FileModel


class FileService:
    """文件服务"""

    def __init__(self):
        self.storage_path = settings.STORAGE_PATH
        self.temp_path = settings.TEMP_PATH
        self.max_size = settings.MAX_FILE_SIZE
        # 初始化加密器
        self.cipher = Fernet(settings.ENCRYPTION_KEY.encode()[:44].ljust(44, b'='))

    def validate_file(self, filename: str, content: bytes) -> tuple[bool, str]:
        """
        验证文件
        返回: (是否有效, 错误信息)
        """
        # 验证文件类型
        ext = filename.rsplit('.', 1)[-1].lower()
        if ext not in settings.ALLOWED_FILE_TYPES:
            return False, f"不支持的文件类型: {ext}"

        # 验证文件大小
        if len(content) > self.max_size:
            return False, f"文件大小超过限制: {self.max_size // 1024 // 1024}MB"

        return True, ""

    def get_storage_path(self, filename: str) -> tuple[str, str]:
        """
        获取文件存储路径
        返回: (完整路径, 相对路径)
        """
        ext = filename.rsplit('.', 1)[-1].lower()
        today = datetime.now().strftime("%Y/%m/%d")
        file_name = f"{uuid.uuid4().hex}.{ext}"
        relative_path = f"{today}/{file_name}"
        full_path = os.path.join(self.storage_path, relative_path)
        return full_path, relative_path

    def encrypt_file(self, content: bytes) -> bytes:
        """加密文件内容"""
        return self.cipher.encrypt(content)

    def decrypt_file(self, content: bytes) -> bytes:
        """解密文件内容"""
        return self.cipher.decrypt(content)

    async def save_file(self, content: bytes, relative_path: str) -> bool:
        """保存文件到存储路径"""
        full_path = os.path.join(self.storage_path, relative_path)

        # 确保目录存在
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        # 加密并保存
        encrypted = self.encrypt_file(content)
        with open(full_path, 'wb') as f:
            f.write(encrypted)

        return True

    async def read_file(self, relative_path: str) -> Optional[bytes]:
        """读取并解密文件"""
        full_path = os.path.join(self.storage_path, relative_path)

        if not os.path.exists(full_path):
            return None

        with open(full_path, 'rb') as f:
            encrypted = f.read()

        return self.decrypt_file(encrypted)

    def get_file_info(self, file: FileModel) -> dict:
        """获取文件信息"""
        return {
            "id": file.id,
            "name": file.name,
            "original_name": file.original_name,
            "category": file.category,
            "file_type": file.file_type,
            "file_size": file.file_size,
            "status": file.status,
            "created_at": file.created_at.isoformat() if file.created_at else None
        }


file_service = FileService()