# 汽车故障诊断助手 MVP

基于硅基流动 Qwen3-8B + BAAI/bge-m3 + FAISS 的低成本汽车故障诊断系统

## 项目结构

```
vehicle_diagnosis/
├── .gitignore
├── requirements.txt
├── PRD.md
├── README.md
├── USAGE.md
├── PROJECT_OPTIMIZATION_REPORT.md
├── .env.example
├── backup/                     # 备份目录（测试脚本和临时数据）
│   ├── scripts/
│   ├── data/
│   └── docs/
├── data/
│   ├── dtc_codes.json          # DTC故障码库（OBD-II标准）
│   └── repair_cases/           # 维修案例库
│       ├── cases.json
│       └── faiss_index/        # FAISS索引
├── frontend/
│   └── index.html              # 纯HTML/JS前端
├── src/
│   ├── __init__.py
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py         # 配置管理
│   ├── core/
│   │   ├── __init__.py
│   │   ├── obd_parser.py       # OBD数据解析
│   │   ├── langchain_integration.py  # LangChain集成
│   │   └── rag_engine.py       # RAG检索引擎
│   └── api/
│       ├── __init__.py
│       └── main.py             # FastAPI主服务
└── scripts/
    └── cleanup.bat             # 清理脚本（Windows）
```

## 快速开始

### 1. 环境准备

```bash
# 克隆或进入项目目录
cd vehicle_diagnosis

# 创建虚拟环境（推荐）
python -m venv venv
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
# 编辑 .env 文件，填入你的API密钥
# 从硅基流动获取密钥：https://siliconflow.cn
```

### 3. 启动服务

```bash
# 启动FastAPI后端
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# 或使用Python模块方式
python -m uvicorn src.api.main:app --reload
```

### 4. 访问前端

打开浏览器访问：
```
http://localhost:8000/frontend/index.html
```

或使用API测试工具访问：
```
http://localhost:8000/docs  # Swagger UI
```

## 项目维护

### 清理临时文件

运行清理脚本删除Python缓存和临时数据：

```bash
# Windows
scripts\cleanup.bat

# Linux/Mac
bash scripts/cleanup.sh
```

### 恢复测试脚本

如需恢复测试脚本，可从备份目录复制：

```bash
copy backup\scripts\*.py scripts\
```

## 技术栈

- **大模型**：硅基流动 Qwen3-8B
- **嵌入模型**：硅基流动 BAAI/bge-m3
- **向量数据库**：FAISS (本地)
- **后端框架**：FastAPI
- **前端**：纯HTML/JS
- **Agent框架**：LangChain

## 成本估算

MVP阶段月成本：**50-200元**

| 项目 | 成本 |
|-----|------|
| Qwen3-8B API调用 | 30-150元 |
| BGE-M3 API调用 | 20-50元 |
| 服务器资源 | 0-100元（使用个人服务器或免费托管） |
| **总计** | **50-200元/月** |

## 下一步计划

1. ✅ 初始化项目结构
2. ✅ 创建DTC故障码库（基于OBD-II标准，40个常见故障码）
3. ✅ 实现OBD数据解析引擎
4. ✅ 实现LangChain集成（Qwen3-8B + BGE-M3）
5. ✅ 实现FAISS向量检索（RAG引擎）
6. ✅ 实现FastAPI后端服务（10+ API端点）
7. ✅ 创建纯HTML/JS前端界面
8. ✅ 编写使用文档（USAGE.md）
9. ✅ 测试并验证MVP功能

## 许可证

MIT License
