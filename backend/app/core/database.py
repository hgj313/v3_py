#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库配置模块
提供数据库连接、会话管理和工具函数
"""

import os
from typing import Optional, Generator
from contextlib import contextmanager

from flask import current_app, g
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError

# 导入全局数据库实例
from app import db


class DatabaseConfig:
    """数据库配置类"""
    
    @staticmethod
    def get_database_url() -> str:
        """获取数据库连接URL"""
        return os.environ.get(
            'DATABASE_URL',
            'sqlite:///../../data/database/steel_optimizer.db'
        )
    
    @staticmethod
    def get_engine_options() -> dict:
        """获取数据库引擎选项"""
        database_url = DatabaseConfig.get_database_url()
        
        if database_url.startswith('sqlite'):
            return {
                'pool_pre_ping': True,
                'pool_recycle': 300,
                'connect_args': {'check_same_thread': False}
            }
        elif database_url.startswith('postgresql'):
            return {
                'pool_size': 10,
                'max_overflow': 20,
                'pool_pre_ping': True,
                'pool_recycle': 3600,
                'echo': os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
            }
        else:
            return {
                'pool_pre_ping': True,
                'pool_recycle': 3600
            }


def init_db(app):
    """初始化数据库"""
    # 配置数据库
    app.config['SQLALCHEMY_DATABASE_URI'] = DatabaseConfig.get_database_url()
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = DatabaseConfig.get_engine_options()
    
    # 初始化SQLAlchemy
    db.init_app(app)
    
    # 创建表
    with app.app_context():
        try:
            db.create_all()
            current_app.logger.info("数据库表创建成功")
        except Exception as e:
            current_app.logger.error(f"数据库表创建失败: {e}")
            raise


def get_db() -> SQLAlchemy:
    """获取数据库实例"""
    return db


def get_session() -> Session:
    """获取数据库会话"""
    return db.session


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """获取独立的数据库会话（上下文管理器）"""
    session = db.session
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        current_app.logger.error(f"数据库操作失败: {e}")
        raise
    finally:
        session.close()


@contextmanager
def get_new_session() -> Generator[Session, None, None]:
    """创建新的数据库会话（上下文管理器）"""
    engine = create_engine(
        DatabaseConfig.get_database_url(),
        **DatabaseConfig.get_engine_options()
    )
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        if current_app:
            current_app.logger.error(f"数据库操作失败: {e}")
        raise
    finally:
        session.close()
        engine.dispose()


def execute_raw_sql(sql: str, params: Optional[dict] = None) -> list:
    """执行原生SQL查询"""
    try:
        with get_db_session() as session:
            result = session.execute(text(sql), params or {})
            return result.fetchall()
    except SQLAlchemyError as e:
        current_app.logger.error(f"SQL执行失败: {e}")
        raise


def check_database_connection() -> bool:
    """检查数据库连接"""
    try:
        with get_db_session() as session:
            session.execute(text('SELECT 1'))
        return True
    except Exception as e:
        current_app.logger.error(f"数据库连接检查失败: {e}")
        return False


def get_database_info() -> dict:
    """获取数据库信息"""
    try:
        database_url = DatabaseConfig.get_database_url()
        
        if database_url.startswith('sqlite'):
            db_type = 'SQLite'
            db_version = 'Unknown'
        elif database_url.startswith('postgresql'):
            db_type = 'PostgreSQL'
            with get_db_session() as session:
                result = session.execute(text('SELECT version()'))
                db_version = result.scalar()
        else:
            db_type = 'Unknown'
            db_version = 'Unknown'
        
        return {
            'type': db_type,
            'version': db_version,
            'url': database_url.split('@')[-1] if '@' in database_url else database_url,
            'connected': check_database_connection()
        }
    except Exception as e:
        current_app.logger.error(f"获取数据库信息失败: {e}")
        return {
            'type': 'Unknown',
            'version': 'Unknown',
            'url': 'Unknown',
            'connected': False,
            'error': str(e)
        }


def cleanup_database():
    """清理数据库连接"""
    try:
        db.session.remove()
        if hasattr(db.engine, 'dispose'):
            db.engine.dispose()
        current_app.logger.info("数据库连接清理完成")
    except Exception as e:
        current_app.logger.error(f"数据库连接清理失败: {e}")


# 数据库工具函数
class DatabaseUtils:
    """数据库工具类"""
    
    @staticmethod
    def safe_commit(session: Session) -> bool:
        """安全提交事务"""
        try:
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            current_app.logger.error(f"事务提交失败: {e}")
            return False
    
    @staticmethod
    def safe_delete(session: Session, obj) -> bool:
        """安全删除对象"""
        try:
            session.delete(obj)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            current_app.logger.error(f"对象删除失败: {e}")
            return False
    
    @staticmethod
    def safe_add(session: Session, obj) -> bool:
        """安全添加对象"""
        try:
            session.add(obj)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            current_app.logger.error(f"对象添加失败: {e}")
            return False
    
    @staticmethod
    def bulk_insert(session: Session, objects: list) -> bool:
        """批量插入对象"""
        try:
            session.add_all(objects)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            current_app.logger.error(f"批量插入失败: {e}")
            return False
    
    @staticmethod
    def get_table_count(session: Session, model_class) -> int:
        """获取表记录数"""
        try:
            return session.query(model_class).count()
        except Exception as e:
            current_app.logger.error(f"获取表记录数失败: {e}")
            return 0
    
    @staticmethod
    def truncate_table(session: Session, model_class) -> bool:
        """清空表数据"""
        try:
            session.query(model_class).delete()
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            current_app.logger.error(f"清空表数据失败: {e}")
            return False
