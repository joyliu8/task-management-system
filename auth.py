from pwdlib import PasswordHash
import os 
import secrets 
import jwt 
#JWT(JSON Web Token): 用于在不同系统之间传递可验证信息的Token格式(一种标准化的token格式)，常用于用户身份验证
from datetime import datetime, timedelta, timezone 
from fastapi import Depends, HTTPException, APIRouter
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from database import get_db
import models 
import schemas 
from sqlalchemy.exc import IntegrityError
from database import SessionLocal 


password_hash = PasswordHash.recommended()
#创建使用推荐哈希算法的工具对象

def hash_password(password: str):
    return password_hash.hash(password)
    #将原始密码转换成密码哈希

def verify_password(plain_password: str, hashed_password: str):
    return password_hash.verify(plain_password, hashed_password)
#验证原始密码与已有哈希是否匹配

SECRET_KEY = (os.getenv("JWT_SECRET_KEY") or secrets.token_hex(32))
#SCRETE_KEY - 用于签名(token上的防伪印章)和验证token的‘密钥’
#getenv: get environment variable (获取环境变量)；"JWT_SECRET_KEY"：环境变量的名称；
#getenv("JWT_SECRET_KEY")：尝试从系统环境变量中获取提前设置好的密钥
#or secrets.token_hex(32): 否则生成一个随机密钥
ALGORITHM = "HS256"
#Token使用的签名算法; HS256是制作和验证印章的方法
ACCESS_TOKEN_EXPIRE_MINUTES = 30
#Token的有效时间，设为30分钟

def create_access_token(user_id: int):
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    #timedelta: duration或者time difference
    payload = {"sub": str(user_id), "exp": expire}
    #payload: 有效载荷(真正需要运送的东西)-Token中携带的数据; sub(subject):用户身份，这里储存用户ID
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return token 

security = HTTPBearer(auto_error=False)
#HTTPBearer: FasstAPI提供的工具，负责从HTTP Request Header中提取Bearer Token 
#auto_error=False：获取不到有效的 Bearer 凭证时，不自动抛出错误，而是让我们自己处理。

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security),
                     db: Session = Depends(get_db)):
    #credentials: 通过Depends(security)获取客户端的身份凭证
    if credentials is None:
        raise HTTPException(status_code=401,
                            detail="Authentication required",
                            headers={"WWW-Authenticate": "Bearer"})
    
    token = credentials.credentials

    try:
        payload = jwt.decode(token, SECRET_KEY, 
                             algorithms=[ALGORITHM],
                             options={"require": ["sub", "exp"]})
        user_id=int(payload["sub"])
        #sub是subject的缩写，用来记录用户身份(ID); 数据类型是字符串

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(status_code=401,
                            detail="Invalid or expired token",
                            headers={"WWW-Authenticate": "Bearer"})
                            #"WWW-Authenticate": Key，HTTP 规定的标准响应头名称
                            #"Bearer": Value，表示要求使用 Bearer 身份验证
    
    user = db.query(models.User). filter(models.User.id == user_id).first()

    if user is None:
        raise HTTPException(status_code=401,
                            detail="User not found",
                            headers={"WWW-Authenticate": "Bearer"})
    
    return user 


router = APIRouter(prefix="/api/auth", tags=["Authentication"])
#prefix: 路径前缀
#tags: 在 Swagger(一个可以查看和测试 API 的交互式文档界面) 中将 API 分类展示
@router.post("/register", response_model=schemas.UserResponse,
             status_code=201)
#将身份验证相关的API集中放在一个独立的Router中

def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(models.User).filter((models.User.username == user.username)
    | #or(或者)
    (models.User.email == user.email)).first()

    if existing_user:
        raise HTTPException(status_code=409, detail="Username or email already exists")
        #409: Conflict-数据冲突
    
    new_user = models.User(username=user.username, email=user.email,
                       password=hash_password(user.password))
    db.add(new_user)

    try:
        db.commit()
    except IntegrityError:
        #数据完整性约束错误; 这里以防两个用户同时注册了相同的用户名
        db.rollback()
        #撤销尚未成功提交的事务
        raise HTTPException(status_code=409,
                        detail="Username or email already exists")
    db.refresh(new_user)

    return new_user 


@router.post("/login", response_model=schemas.Token)

def login(user: schemas.UserLogin, db: Session = Depends(get_db)):
    #user: 客户端提交的用户名和原始密码
    db_user = db.query(models.User).filter(models.User.username == user.username).first()
    #db_user: 从数据库中查询到的用户信息，包含密码哈希
    if db_user is None or not verify_password(user.password, db_user.password):
        raise HTTPException(status_code=401,
                            detail="Invalid login credentials",
                            headers={"WWW-Authenticate": "Bearer"})

    access_token = create_access_token(db_user.id)
    #验证成功，调用之前定义的create_access_token()生成JWT

    return{"access_token": access_token, "token_type": "bearer"}
    #返回token

@router.get("/me", response_model=schemas.UserResponse)
def get_me(current_user: models.User = Depends(get_current_user)):
    #获取当前用户信息
    return current_user


def validate_task_request(credentials):
    #验证发送任务请求的用户是否具有有效的身份凭证
    with SessionLocal() as db:
        #with...as...: context manager(上下文管理器): 创建session, 将其赋值给db, 并在代码块执行结束后自动关闭session
        get_current_user(credentials, db)
        #验证用户身份


