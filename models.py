from datetime import datetime, timezone

from sqlalchemy import (Column, Integer, String, Text, DateTime, ForeignKey, CheckConstraint)

from sqlalchemy.orm import relationship 

from database import Base

def utc_now():
    return datetime.now(timezone.utc)

#Users Table
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password = Column(String, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    #每当创建一个新用户或任务时，SQLAlchemy 会自动调用 utc_now 获取当前时间。
    tasks = relationship("Task", back_populates="user") 
    #tasks是user对象的一个属性
    #back_populates用来指定对方模型中与当前关系相对应的属性名称(反向填充)


#Tasks Table
class Task(Base):

    __tablename__="tasks"
    __table_args__ = (CheckConstraint("status IN ('pending', 'in_progress', 'completed')"), 
                      CheckConstraint("priority IN ('low', 'medium', 'high')"), )
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String, default="pending", nullable=False)
    priority = Column(String, default="medium", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)
    user = relationship("User", back_populates="tasks")