"""
认证路由
"""
from datetime import timedelta
import hashlib
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import select
from pydantic import BaseModel
import urllib.request
import urllib.error
import json

from app.database import get_db
from app.models.admin import Admin
from app.models.employee import Employee
from app.models.store import Store
from app.utils.auth import create_access_token, get_current_user

router = APIRouter()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return hashlib.sha256(plain_password.encode()).hexdigest() == hashed_password


# 请求/响应模型
class LoginRequest(BaseModel):
    username: str
    password: str


class SendCodeRequest(BaseModel):
    emp_no: str


class VerifyCodeRequest(BaseModel):
    emp_no: str
    code: str
    msg_id: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_type: str
    user_info: dict


class UserInfoResponse(BaseModel):
    id: int
    username: str
    name: str
    user_type: str
    store_id: int = None


def call_send_code_api(emp_no: str):
    """调用发送验证码接口"""
    url = "https://gateway2.ihotwind.cn/auth/qywx/sendCode"
    payload = json.dumps({
        "empNo": emp_no,
        "content": "热风供应链系统登录验证码：%s， 有效期9分钟!",
        "type": "4"
    }, ensure_ascii=False).encode('utf-8')

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            'Content-Type': 'application/json; charset=utf-8'
        },
        method='POST'
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode('utf-8'))
            return data
    except Exception as e:
        return {"code": 500, "message": str(e)}


def call_verify_code_api(emp_no: str, code: str, msg_id: str):
    """调用校验验证码接口"""
    url = "https://gateway2.ihotwind.cn/auth/qywx/validCode"
    payload = json.dumps({
        "empNo": emp_no,
        "code": code,
        "msgId": msg_id
    }, ensure_ascii=False).encode('utf-8')

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            'Content-Type': 'application/json; charset=utf-8'
        },
        method='POST'
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode('utf-8'))
            return data
    except Exception as e:
        return {"code": 500, "message": str(e)}


@router.post("/send-code")
def send_verification_code(request: SendCodeRequest, db: Session = Depends(get_db)):
    """发送验证码（员工登录）"""
    # 验证员工是否存在且在职
    employee = db.query(Employee).filter(
        Employee.employee_no == request.emp_no,
        Employee.status == 1
    ).first()

    if not employee:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="工号不存在或员工已离职"
        )

    # 调用发送验证码接口
    result = call_send_code_api(request.emp_no)

    if result.get('code') == 200 or result.get('success'):
        return {
            "message": "验证码已发送",
            "msg_id": result.get('data', {}).get('msgId') or result.get('msgId')
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get('message', '验证码发送失败')
        )


@router.post("/verify-code", response_model=LoginResponse)
def verify_code_login(request: VerifyCodeRequest, db: Session = Depends(get_db)):
    """验证码登录（员工）"""
    # 验证员工是否存在且在职
    employee = db.query(Employee).filter(
        Employee.employee_no == request.emp_no,
        Employee.status == 1
    ).first()

    if not employee:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="工号不存在或员工已离职"
        )

    # 调用验证码校验接口
    result = call_verify_code_api(request.emp_no, request.code, request.msg_id)

    if result.get('code') == 200 or result.get('success'):
        # 验证成功，生成token
        access_token = create_access_token(
            data={"user_id": employee.id, "user_type": "employee"}
        )
        employee_dict = employee.to_dict()
        employee_dict["store_name"] = None
        if employee.store_id:
            store = db.query(Store).filter(Store.id == employee.store_id).first()
            if store:
                employee_dict["store_name"] = store.store_name
        return LoginResponse(
            access_token=access_token,
            user_type="employee",
            user_info=employee_dict
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get('message', '验证码校验失败')
        )


@router.post("/login", response_model=LoginResponse)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    用户登录
    - 管理员使用账号密码登录（需要验证密码）
    - 员工不使用密码登录，请使用验证码登录
    """
    # 先尝试管理员登录
    admin = db.query(Admin).filter(
        Admin.username == request.username, Admin.status == 1
    ).first()

    if admin:
        # 验证密码
        if not admin.password or not verify_password(request.password, admin.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误"
            )

        access_token = create_access_token(
            data={"user_id": admin.id, "user_type": "admin"}
        )
        return LoginResponse(
            access_token=access_token,
            user_type="admin",
            user_info=admin.to_dict()
        )

    # 员工不支持密码登录
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="用户名或密码错误，员工请使用验证码登录"
    )


@router.post("/login/form")
def login_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """OAuth2 表单登录（用于Swagger文档）"""
    request = LoginRequest(username=form_data.username, password=form_data.password)
    result = login(request, db)
    return {
        "access_token": result.access_token,
        "token_type": result.token_type
    }


@router.get("/me", response_model=UserInfoResponse)
def get_current_user_info(
    current_user: dict = Depends(get_current_user)
):
    """获取当前登录用户信息"""
    user = current_user["user"]
    user_type = current_user["user_type"]

    return UserInfoResponse(
        id=user.id,
        username=getattr(user, 'username', user.employee_no),
        name=user.name,
        user_type=user_type,
        store_id=getattr(user, 'store_id', None)
    )


@router.post("/logout")
def logout():
    """退出登录"""
    return {"message": "退出成功"}