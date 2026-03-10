# 汽车故障诊断助手 MVP 使用文档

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

### 2. 配置API密钥

```bash
# 编辑 .env 文件，填入你的硅基流动API密钥
SILICONFLOW_API_KEY=your_api_key_here
```

获取API密钥：https://siliconflow.cn

### 3. 启动服务

```bash
# 启动FastAPI后端
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

# 或使用Python模块方式
python -m uvicorn src.api.main:app --reload
```

### 5. 访问界面

打开浏览器访问：
```
http://localhost:8000/frontend/index.html
```

或访问API文档：
```
http://localhost:8000/docs
```

## 使用指南

### 通过Web界面诊断

1. **输入故障现象**
   - 在"故障现象描述"框中输入车辆的具体症状
   - 例如："怠速抖动，冷启动困难，加速无力"

2. **上传OBD故障码（可选）**
   - 如果有OBD诊断仪，可以读取故障码
   - 多个故障码用逗号分隔
   - 例如："P0301, P0302, P0171"

3. **填写车辆信息（可选）**
   - 可以提供车辆品牌、型号、里程等信息
   - 有助于提高诊断准确性
   - JSON格式：`{"model": "大众迈腾", "mileage": 85000}`

4. **点击"开始诊断"**
   - 等待AI生成诊断报告
   - 系统会同时检索相似案例

5. **查看诊断结果**
   - 诊断报告包含根因分析、维修方案、费用估算
   - 相似案例列表显示历史维修案例

### 通过API调用

#### 生成诊断报告

```bash
curl -X POST http://localhost:8000/diagnose \
  -H "Content-Type: application/json" \
  -d '{
    "symptoms": "怠速抖动，冷启动困难",
    "dtc_codes": ["P0301", "P0302"],
    "vehicle_info": {
      "model": "大众迈腾 2019款 330TSI",
      "mileage": 85000
    }
  }'
```

#### 检索相似案例

```bash
curl -X POST http://localhost:8000/retrieve \
  -H "Content-Type: application/json" \
  -d '{
    "query": "大众迈腾 怠速抖动",
    "dtc_codes": ["P0301", "P0302"],
    "k": 5
  }'
```

#### 获取DTC故障码列表

```bash
curl http://localhost:8000/dtc-codes
```

#### 获取系统统计信息

```bash
curl http://localhost:8000/stats
```

## API接口文档

### POST /diagnose
生成诊断报告

**请求参数**：
- `symptoms` (string): 故障现象描述
- `dtc_codes` (array): 故障码列表
- `vehicle_info` (object): 车辆信息

**响应**：
```json
{
  "success": true,
  "diagnosis": "【智能诊断报告】...",
  "model": "qwen3-8b"
}
```

### POST /retrieve
检索相似案例

**请求参数**：
- `query` (string): 查询文本
- `dtc_codes` (array): 故障码列表
- `k` (int): 返回结果数量，默认5

**响应**：
```json
{
  "success": true,
  "results": [
    {
      "case_id": "CASE_001",
      "vehicle": {...},
      "root_cause": "点火线圈老化",
      "solution": "更换1-2缸点火线圈",
      "cost": {...},
      "similarity": 0.85
    }
  ]
}
```

### GET /dtc-codes
获取DTC故障码列表

### GET /stats
获取系统统计信息

## 项目结构

```
vehicle_diagnosis/
├── data/                    # 数据文件
│   ├── dtc_codes.json      # DTC故障码库
│   └── repair_cases/       # 维修案例库
│       ├── cases.json      # 案例数据
│       └── faiss_index/    # FAISS索引
├── frontend/                # 前端文件
│   └── index.html          # Web界面
├── src/
│   ├── api/                # FastAPI服务
│   │   └── main.py         # 主服务文件
│   ├── config/             # 配置管理
│   │   └── settings.py     # 配置文件
│   └── core/               # 核心模块
│       ├── obd_parser.py       # OBD解析器
│       ├── langchain_integration.py  # LangChain集成
│       └── rag_engine.py       # RAG检索引擎
├── scripts/                 # 脚本文件
│   └── cleanup.bat         # 清理脚本（Windows）
├── backup/                  # 备份目录（测试脚本和临时数据）
│   ├── scripts/
│   ├── data/
│   └── docs/
├── .env                     # 环境变量（需创建）
├── requirements.txt         # 依赖列表
├── PRD.md                   # 产品需求文档
├── README.md                # 项目说明
└── PROJECT_OPTIMIZATION_REPORT.md  # 优化报告
```

## 成本控制

### MVP阶段月成本：50-200元

| 项目 | 成本 | 说明 |
|-----|------|------|
| Qwen3-8B API调用 | 30-150元 | 按调用次数计费 |
| BGE-M3 API调用 | 20-50元 | 嵌入向量生成 |
| 服务器资源 | 0-100元 | 使用个人服务器或免费托管 |
| **总计** | **50-200元/月** | 可控的成本 |

### 成本优化建议

1. **控制调用频率**：避免重复诊断相同问题
2. **使用免费额度**：硅基流动提供免费额度
3. **本地缓存**：对常见问题使用本地缓存
4. **批量处理**：合并多个请求减少调用次数

## 故障排除

### 1. API密钥错误

**问题**：`未提供API密钥` 或 `Invalid API key`

**解决**：
- 检查 `.env` 文件中的 `SILICONFLOW_API_KEY` 是否正确
- 确认API密钥在硅基流动平台可用
- 重启服务使环境变量生效

### 2. 连接失败

**问题**：`Connection refused` 或 `Timeout`

**解决**：
- 检查后端服务是否运行：`uvicorn src.api.main:app --reload`
- 检查端口是否被占用：`netstat -ano | findstr :8000`
- 检查防火墙设置

### 3. 数据加载失败

**问题**：`RAG引擎加载失败`

**解决**：
- 检查数据目录是否存在：`data/repair_cases/`
- 检查是否有足够的磁盘空间
- 运行数据初始化脚本：`python backup/scripts/init_data.py`
- 检查是否有足够的磁盘空间

### 4. 前端无法访问

**问题**：`404 Not Found`

**解决**：
- 确认前端文件存在：`frontend/index.html`
- 检查服务是否正确配置静态文件服务
- 尝试直接访问：`http://localhost:8000/frontend/index.html`

## 下一步计划

1. ✅ 初始化项目结构
2. ✅ 创建DTC故障码库
3. ✅ 实现OBD数据解析引擎
4. ✅ 实现LangChain集成
5. ✅ 实现FAISS向量检索
6. ✅ 实现FastAPI后端服务
7. ✅ 创建纯HTML/JS前端界面
8. ⏳ 扩充维修案例库
9. ⏳ 优化诊断Prompt
10. ⏳ 添加更多车型支持
11. ⏳ 实现用户反馈收集
12. ⏳ 性能优化和测试

## 技术支持

- 项目文档：查看 `PRD.md`
- API文档：访问 `http://localhost:8000/docs`
- 问题反馈：检查控制台日志

## 许可证

MIT License
