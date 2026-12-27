from fastapi import FastAPI, Depends, HTTPException, Response 
#FastAPI:创建后端应用; Depends:自动获取函数需要的依赖，例如数据库Session; HPPTException:处理HTTP请求错误; Response:自定义HTTP响应
from sqlalchemy.orm import Session
from database import engine, Base, get_db
import models 
import schemas 
#导入之前写好的文件
import math 
#math用于计算分页的总页数
from typing import Optional, Literal 
#Optional允许参数为None; Literal限制参数的可选值
from fastapi import Query 
#Query定义和验证URL中的查询参数
import auth
from auth import get_current_user
from fastapi import Request 
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException 


Base.metadata.create_all(bind=engine)
#创建数据库表
app = FastAPI(title="Task Management System")
#创建FastAPI应用; API规定前端和后端如何交互(contract-功能与数据)
app.include_router(auth.router)
#将三个身份验证API注册到主应用中
@app.middleware("http")
#注册HTTP中间件
async def authentication_middleware(request: Request, call_next):
     #request: Request - 客户端发送的HTTP请求对象
     path = request.url.path
     #获取请求的访问路径
     if path == "/api/tasks" or path.startswith("/api/tasks/"):
          try:
               credentials = await auth.security(request)
               #提取Token
               await run_in_threadpool(auth.validate_task_request, credentials)
               #await - Python的异步编程语法
               #run_in_threadpool() - 在线程池中执行同步数据库操作
          except HTTPException as exc:
               #exc是exception的缩写，表示捕获到异常对象
               return JSONResponse(status_code=exc.status_code,
                                   content={"success": False,
                                            "message": exc.detail},
                                   headers=exc.headers)
     return await call_next(request)
     #等待后续请求处理完成并返回响应; 
     #call_next(request) - 异步函数, 让请求继续进入后续处理流程，是中间件将请求继续向下传递的关键
     #await 不仅用于控制操作的先后顺序，也用于执行异步操作并获取它的结果。

@app.exception_handler(RequestValidationError)
#RequestValidationError: 请求数据验证失败的异常类型(处理输入数据不符合规范的问题)
async def validation_error_handler(request: Request, exc: RequestValidationError):
#注册异常处理函数
     return JSONResponse(status_code=400, content={"success": False,
                                                   "message": "Invalid request data"})
     #JSONResponse(): 生成JSON格式的HTTP响应; Content: 响应中包含的数据

@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request,
                            exc: StarletteHTTPException):
     return JSONResponse(status_code=exc.status_code,
                         #原来的错误状态码
                         content={"success": False, "message": exc.detail},
                         headers=exc.headers)

@app.exception_handler(Exception)
#500 internal server error(通常不属于客户端错误, 兜底处理其他未被捕获的异常--数据验证和http异常之外的)
async def internal_error_handler(request: Request,
                                 exc: Exception):
     return JSONResponse(status_code=500, content={"success": False,
                                                   "message": "Internal server error"})
     

@app.post("/api/tasks",
#使用http POST方法; /api/tasks - API的访问路径
          response_model=schemas.TaskResponse,
          #规定返回数据的格式
          status_code=201)
def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db),
                current_user: models.User = Depends(get_current_user)):
    #task:验证输入数据；db: 获取session; current_user: 验证用户身份
    new_task = models.Task(user_id=current_user.id,
                #执行create_task()
                           **task.model_dump())
                            #model_dump()将pydantic对象转换成python dictionary； **将字典解包，作为函数的关键字参数传入
    db.add(new_task)
    db.commit()
    #告诉session把当前事务中所有修改正式保存
    db.refresh(new_task)
    #从数据库中重新读取数据，获取自动生成的ID、时间等信息

    return new_task
#数据的变化：客户端发送JSON -- Pydantic对象(task) -- SQLAlchemy对象(new_task) --客户端收到JSON
#SQLAlchemy将Python操作转换成SQL指令


@app.get("/api/tasks", response_model=schemas.TaskPage)
def get_tasks(status: Optional[schemas.TaskStatus] = None, priority: Optional[schemas.TaskPriority] = None,
              #status: 按状态筛选
              search: Optional[str] = None, sort: Literal["created_at"] = "created_at",
              #search: 搜索关键词；sort:按哪个字段排序
              order: Literal["asc", "desc"] = "desc", page: int = Query(default=1, ge=1),
              #ge=1 Greater than or equal to 1
              limit: int = Query(default=10, ge=1),
              db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    #以上参数是query parameters
    query = db.query(models.Task).filter(models.Task.user_id == current_user.id)

    if status is not None: 
         query = query.filter(models.Task.status == status)
         #filtering by status 
    
    if priority is not None:
         query = query.filter(models.Task.priority == priority)
         #filtering by priority 
    
    if search is not None:
         query = query.filter(models.Task.title.icontains(search, autoescape=True))
         #searching by title
         #contains: 包含某个字符串；i: case-insensitive; autoescape=True: 将%，_等特殊通配符(一个符号可以代表其他字符)作为普通字符搜索
    
    total = query.count()
    #统计符合当前查询条件的记录总数（经过筛选和搜索之后、分页之前的任务数量）

    if order == "asc":
         query = query.order_by(models.Task.created_at.asc(),
                        #order_by(): 按照指定字段排序；按照任务创建的时间排序
                                models.Task.id.asc())
                        #如果两个任务的创建时间相同，再按照ID排序
    else:
         query = query.order_by(models.Task.created_at.desc(),
                                models.Task.id.desc())
    #Sorting 

    offset = (page - 1) * limit
    #offset表示要跳过多少数据：当前页之前有多少数据没有显示
    tasks = query.offset(offset).limit(limit).all()
    #获取当前页面的数据；.offset(offset): 跳过指定数量的数据; .limit(limit): 限制最多获取多少条数据
    total_pages = math.ceil(total/limit)
    #一共多少页；ceil是ceiling的缩写，表示向上取整
    return{"data": tasks, "total": total, "page": page, "limit": limit,
           "total_pages": total_pages}
    #Pagination 

    return tasks 

@app.get("/api/tasks/{task_id}", response_model=schemas.TaskResponse)
#{task_id} - Path Parameter(路径参数)
def get_task(task_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    #.first(): 获取第一条符合条件的记录，没有则返回None
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    return task

@app.patch("/api/tasks/{task_id}", response_model=schemas.TaskResponse)
def update_task(task_id: int, task_update: schemas.TaskUpdate, db: Session = Depends(get_db),
                current_user: models.User = Depends(get_current_user)):
    #task_update:schemas.TaskUpdate - 需要知道修改什么内容；FastAPI会自动使用TaskUpdate验证客户端发送的数据
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
    if task.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")
    update_data = task_update.model_dump(exclude_unset=True)
    #exclude_unset=True: 只提取客户端实际提供的字段; model_dump() --pydantic自带的方法，导出数据转换成python dictionary 
    for key, value in update_data.items():
         #.items()是python自带的方法，用来同时获取字典中的key和value
         setattr(task, key, value)
         #setattr设置属性--用来修改对象的属性值；setattr基本语法：setattr(object, name, value); 使用for loop是为了允许用户同时修改多个属性

    db.commit()
    db.refresh(task)

    return task 

@app.delete("/api/tasks/{task_id}", status_code=204)
#fastAPI默认的成功响应状态吗是200 OK，当需要返回其他状态码时，需要指定
def delete_task(task_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
     task = db.query(models.Task).filter(models.Task.id == task_id).first()
     if task is None:
           raise HTTPException(status_code=404, detail="Task not found")
     if task.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied")

     db.delete(task)
     db.commit()

     return Response(status_code=204)
    #status_code=204: 操作成功，但不返回数据


    




