from datetime import datetime
from typing import Optional, Literal
#Optional 允许数据为None; Literal限制数据的可选值
from pydantic import BaseModel, Field, ConfigDict, model_validator 
#Field设置字段的验证规则；ConfigDict配置数据模型(给数据模型设置额外的规则); model_validator自定义验证规则
from pydantic import EmailStr

TaskStatus = Literal["pending", "in_progress", "completed"]
TaskPriority = Literal["low", "medium", "high"]

class TaskCreate(BaseModel):
    #继承Pydantic的数据验证功能;只规定客户端创建任务时需要提供的数据
    title: str = Field(min_length=1)
    description: Optional[str] = None
    #描述可以不提供
    status: TaskStatus = "pending"
    #默认状态为pending
    priority: TaskPriority = "medium"
    #默认优先级为medium

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1)
    description: Optional[str] = None 
    status: Optional[TaskStatus] = None 
    priority: Optional[TaskPriority] = None 

    @model_validator(mode="after")
    #mode="after", 在Pydantic完成基础验证后，再执行自定义验证;针对taskupdate的验证规则
    def check_null_fields(self):
        for name in ("title", "status", "priority"):
            if (name in self.model_fields_set
                #self.model_fields_set：用户实际提供的字段集合
                and getattr(self, name) is None):
                #getattr(self, name):获取指定属性的值
                raise ValueError(f"{name} cannot be null")
        return self 
        #返回验证通过的对象

class TaskResponse(BaseModel):
    #后台返回给客户端的任务数据应该包含哪些字段，以及这些字段的数据类型
    model_config = ConfigDict(from_attributes=True)
    #允许Pydantic从SQLAlchemy对象属性中读取数据
    id: int
    user_id:int
    title: str
    description: Optional[str]
    status: TaskStatus
    priority: TaskPriority
    created_at:datetime
    updated_at: datetime

class TaskPage(BaseModel):
    #定义分页返回的数据格式；规定分页结果应该长什么样
    data: list[TaskResponse]
    #data是一个列表；里面的每一个任务都必须符合之前定义的TaskResponse的数据规范
    #任务列表；当前页面包含的任务
    total: int
    #符合查询条件的任务总数
    page: int
    #当前页码
    limit: int
    #每页最多显示多少条
    total_pages: int 

class UserCreate(BaseModel):
    #用户注册
    username: str = Field(min_length=1)
    email: EmailStr
    #邮箱必填；EmailStr: Pydantic提供的一种特殊数据类型，用来验证邮箱地址的格式是否合法
    password: str = Field(min_length=8)

class UserLogin(BaseModel):
    #用户登录
    username: str
    password: str

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: EmailStr
    created_at: datetime

class Token(BaseModel):
    #Token是令牌：用户登录成功后，后端颁发的一张临时电子通行证
    access_token: str
    #用于访问受保护API的令牌
    token_type: str = "bearer"
    #token_type: 身份验证方式(采用bearer验证方式)的标识 -- 客户端按照什么格式把token发送给后端 (Authorization: Bearer abc123)
    #"bearer":字符串值(string value)：标识Token的使用方式; 持有效令牌(token)的人可以使用它进行身份验证








    
