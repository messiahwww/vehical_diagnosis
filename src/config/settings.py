"""
配置管理模块
"""

from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """应用配置"""
    
    # API密钥
    siliconflow_api_key: str = os.getenv("SILICONFLOW_API_KEY", "your_api_key_here")
    
    # 模型配置
    qwen_model: str = os.getenv("QWEN_MODEL", "qwen3-8b")
    bge_model: str = os.getenv("BGE_MODEL", "BAAI/bge-m3")
    
    # 服务配置
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    debug: bool = os.getenv("DEBUG", "True").lower() == "true"
    
    # FAISS配置
    faiss_index_path: str = os.getenv("FAISS_INDEX_PATH", "data/repair_cases/faiss_index")
    faiss_metric: str = os.getenv("FAISS_METRIC", "cosine")
    
    # Prompt配置
    max_context_cases: int = int(os.getenv("MAX_CONTEXT_CASES", "5"))
    confidence_threshold: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.6"))
    
    # 数据路径
    dtc_codes_path: str = "data/dtc_codes.json"
    repair_cases_path: str = "data/repair_cases"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
