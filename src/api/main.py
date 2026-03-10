"""
FastAPI后端服务
提供RESTful API接口
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Dict, List, Any, Optional
import os
import sys

# 添加src目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.obd_parser import OBDParser
from core.langchain_integration import QwenLLM, EmbeddingService
from core.rag_engine import RAGEngine
from core.conversation_manager import ConversationManager
from config.settings import settings


# 创建FastAPI应用
app = FastAPI(
    title="汽车故障诊断助手 API",
    description="基于Qwen3-8B + BGE-M3 + FAISS的汽车故障诊断系统",
    version="0.1.0"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局变量
obd_parser: Optional[OBDParser] = None
llm: Optional[QwenLLM] = None
rag_engine: Optional[RAGEngine] = None
conversation_store: Dict[str, ConversationManager] = {}


class DiagnosisRequest(BaseModel):
    """诊断请求"""
    symptoms: str = ""
    dtc_codes: List[str] = []
    vehicle_info: Dict[str, Any] = {}
    freeze_frame: Optional[Dict[str, Any]] = None
    session_id: Optional[str] = None


class DiagnosisResponse(BaseModel):
    """诊断响应"""
    success: bool
    diagnosis: Optional[str] = None
    error: Optional[str] = None
    model: Optional[str] = None
    session_id: Optional[str] = None
    needs_clarification: bool = False
    clarification_questions: List[str] = []


class ClarifyRequest(BaseModel):
    """澄清请求"""
    session_id: str
    response: str
    response_type: str = "text"


class ClarifyResponse(BaseModel):
    """澄清响应"""
    success: bool
    message: Optional[str] = None
    questions: List[str] = []
    next_action: str = "clarify"
    session_id: str


class HistoryRequest(BaseModel):
    """历史记录请求"""
    session_id: str


class HistoryResponse(BaseModel):
    """历史记录响应"""
    success: bool
    history: List[Dict[str, Any]] = []
    summary: Dict[str, Any] = {}
    error: Optional[str] = None


class RetrieveRequest(BaseModel):
    """检索请求"""
    query: str = ""
    dtc_codes: List[str] = []
    symptoms: List[str] = []
    k: int = 5


class RetrieveResponse(BaseModel):
    """检索响应"""
    success: bool
    results: List[Dict[str, Any]] = []
    error: Optional[str] = None


@app.on_event("startup")
async def startup_event():
    """应用启动时初始化"""
    global obd_parser, llm, rag_engine
    
    print("正在初始化诊断系统...")
    
    try:
        # 初始化OBD解析器
        obd_parser = OBDParser()
        print("✓ OBD解析器初始化完成")
        
        # 初始化LLM
        llm = QwenLLM(model_name=settings.qwen_model)
        print(f"✓ LLM ({settings.qwen_model}) 初始化完成")
        
        # 初始化RAG引擎
        rag_engine = RAGEngine()
        if rag_engine.load_data():
            stats = rag_engine.get_statistics()
            print(f"✓ RAG引擎加载完成 ({stats['total_cases']} 个案例)")
        else:
            print("⚠ RAG引擎初始化失败，将使用示例数据")
        
        print("诊断系统初始化完成！")
        
    except Exception as e:
        print(f"初始化失败: {e}")
        raise HTTPException(status_code=500, detail=f"初始化失败: {str(e)}")


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "汽车故障诊断助手 API",
        "version": "0.1.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.post("/diagnose", response_model=DiagnosisResponse)
async def diagnose(request: DiagnosisRequest):
    """
    生成诊断报告（支持多轮对话）
    
    Args:
        request: 诊断请求
        
    Returns:
        诊断报告
    """
    try:
        if not llm:
            raise HTTPException(status_code=503, detail="LLM未初始化")
        
        # 获取或创建对话管理器
        session_id = request.session_id
        if session_id and session_id in conversation_store:
            conv = conversation_store[session_id]
        else:
            conv = ConversationManager()
            if session_id:
                # 尝试加载历史对话
                loaded_conv = ConversationManager.load(session_id)
                if loaded_conv:
                    conv = loaded_conv
        
        # 添加用户消息
        conv.add_user_message(
            message=request.symptoms or "诊断请求",
            message_type="symptoms",
            data={
                "symptoms": request.symptoms.split(",") if request.symptoms else [],
                "dtc_codes": request.dtc_codes,
                "vehicle_info": request.vehicle_info
            }
        )
        
        # 生成诊断报告
        result = llm.generate_diagnosis(
            symptoms=request.symptoms,
            dtc_codes=request.dtc_codes,
            vehicle_info=request.vehicle_info,
            freeze_frame=request.freeze_frame
        )
        
        # 保存对话
        conv.add_assistant_message(
            message=result.get("diagnosis", ""),
            message_type="diagnosis",
            data={"diagnosis": result}
        )
        
        conv.save()
        
        # 如果会话ID是新生成的，添加到存储
        if conv.session_id not in conversation_store:
            conversation_store[conv.session_id] = conv
        
        return DiagnosisResponse(
            success=result.get("success", False),
            diagnosis=result.get("diagnosis"),
            error=result.get("error"),
            model=result.get("model"),
            session_id=conv.session_id,
            needs_clarification=False,
            clarification_questions=[]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/clarify", response_model=ClarifyResponse)
async def clarify(request: ClarifyRequest):
    """
    处理用户对追问的回答
    
    Args:
        request: 澄清请求
        
    Returns:
        澄清响应
    """
    try:
        # 获取对话管理器
        if request.session_id in conversation_store:
            conv = conversation_store[request.session_id]
        else:
            conv = ConversationManager.load(request.session_id)
            if not conv:
                raise HTTPException(status_code=404, detail=f"会话 {request.session_id} 未找到")
        
        # 添加用户回答
        conv.add_user_message(
            message=request.response,
            message_type="clarification",
            data={"response": request.response, "response_type": request.response_type}
        )
        
        # 生成下一步行动
        next_action = conv.generate_next_action()
        
        # 保存对话
        conv.save()
        
        if next_action["action"] == "clarify":
            return ClarifyResponse(
                success=True,
                message="请提供更多信息",
                questions=next_action.get("questions", []),
                next_action="clarify",
                session_id=conv.session_id
            )
        else:
            # 可以进行诊断
            diagnosis_data = next_action.get("diagnosis_data", {})
            
            result = llm.generate_diagnosis(
                symptoms=diagnosis_data.get("symptoms", []),
                dtc_codes=diagnosis_data.get("dtc_codes", []),
                vehicle_info=diagnosis_data.get("vehicle_info", {}),
                freeze_frame=diagnosis_data.get("freeze_frame", {})
            )
            
            conv.add_assistant_message(
                message=result.get("diagnosis", ""),
                message_type="diagnosis",
                data={"diagnosis": result}
            )
            
            conv.save()
            
            return ClarifyResponse(
                success=result.get("success", False),
                message=result.get("diagnosis"),
                questions=[],
                next_action="diagnose",
                session_id=conv.session_id
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/retrieve", response_model=RetrieveResponse)
async def retrieve(request: RetrieveRequest):
    """
    检索相似案例
    
    Args:
        request: 检索请求
        
    Returns:
        检索结果
    """
    try:
        if not rag_engine:
            raise HTTPException(status_code=503, detail="RAG引擎未初始化")
        
        # 构建检索查询
        if request.query:
            query = request.query
        else:
            # 组合DTC和症状
            parts = []
            if request.dtc_codes:
                parts.append(f"故障码: {' '.join(request.dtc_codes)}")
            if request.symptoms:
                parts.append(f"症状: {' '.join(request.symptoms)}")
            query = " ".join(parts)
        
        # 执行检索
        results = rag_engine.retrieve(query, k=request.k)
        
        # 转换为响应格式
        retrieved_cases = [
            {
                "case_id": case.get("case_id"),
                "vehicle": case.get("vehicle"),
                "symptoms": case.get("symptoms"),
                "dtc": case.get("dtc"),
                "root_cause": case.get("root_cause"),
                "solution": case.get("solution"),
                "cost": case.get("cost"),
                "similarity": score
            }
            for case, score in results
        ]
        
        return RetrieveResponse(success=True, results=retrieved_cases)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cases", response_model=Dict[str, Any])
async def list_cases():
    """
    获取所有案例
    
    Returns:
        案例列表和统计信息
    """
    try:
        if not rag_engine:
            raise HTTPException(status_code=503, detail="RAG引擎未初始化")
        
        cases = rag_engine.get_all_cases()
        stats = rag_engine.get_statistics()
        
        return {
            "success": True,
            "cases": cases,
            "statistics": stats
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cases/{case_id}")
async def get_case(case_id: str):
    """
    获取指定案例
    
    Args:
        case_id: 案例ID
        
    Returns:
        案例详情
    """
    try:
        if not rag_engine:
            raise HTTPException(status_code=503, detail="RAG引擎未初始化")
        
        case = rag_engine.get_case_by_id(case_id)
        
        if not case:
            raise HTTPException(status_code=404, detail=f"案例 {case_id} 未找到")
        
        return {"success": True, "case": case}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_stats():
    """
    获取系统统计信息
    
    Returns:
        统计信息
    """
    try:
        if not rag_engine:
            raise HTTPException(status_code=503, detail="RAG引擎未初始化")
        
        stats = rag_engine.get_statistics()
        
        return {
            "success": True,
            "statistics": stats
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/dtc-codes")
async def get_dtc_codes(limit: int = 100):
    """
    获取DTC故障码列表
    
    Args:
        limit: 返回数量限制
        
    Returns:
        故障码列表
    """
    try:
        if not obd_parser:
            raise HTTPException(status_code=503, detail="OBD解析器未初始化")
        
        dtc_codes = obd_parser.dtc_codes.get("dtc_codes", [])
        
        return {
            "success": True,
            "total": len(dtc_codes),
            "codes": dtc_codes[:limit]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/dtc-codes/{code}")
async def get_dtc_code(code: str):
    """
    获取指定DTC故障码详情
    
    Args:
        code: 故障码
        
    Returns:
        故障码详情
    """
    try:
        if not obd_parser:
            raise HTTPException(status_code=503, detail="OBD解析器未初始化")
        
        code_upper = code.upper()
        
        for dtc in obd_parser.dtc_codes.get("dtc_codes", []):
            if dtc.get("code", "").upper() == code_upper:
                return {"success": True, "code": dtc}
        
        raise HTTPException(status_code=404, detail=f"故障码 {code_upper} 未找到")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/history", response_model=HistoryResponse)
async def get_history(request: HistoryRequest):
    """
    获取对话历史
    
    Args:
        request: 历史记录请求
        
    Returns:
        对话历史
    """
    try:
        if request.session_id in conversation_store:
            conv = conversation_store[request.session_id]
        else:
            conv = ConversationManager.load(request.session_id)
            if not conv:
                raise HTTPException(status_code=404, detail=f"会话 {request.session_id} 未找到")
        
        return HistoryResponse(
            success=True,
            history=conv.history,
            summary=conv.get_summary()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """
    删除会话
    
    Args:
        session_id: 会话ID
        
    Returns:
        删除结果
    """
    try:
        if session_id in conversation_store:
            del conversation_store[session_id]
        
        # 删除保存的对话文件
        conv_file = f"data/conversations/{session_id}.json"
        if os.path.exists(conv_file):
            os.remove(conv_file)
        
        return {"success": True, "message": f"会话 {session_id} 已删除"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 前端文件服务
@app.get("/frontend/{path:path}")
async def serve_frontend(path: str):
    """
    服务前端文件
    
    Args:
        path: 文件路径
        
    Returns:
        前端文件
    """
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    frontend_path = os.path.join(project_root, "frontend", path)
    
    if os.path.isfile(frontend_path):
        return FileResponse(frontend_path)
    
    # 如果文件不存在，返回index.html
    index_path = os.path.join(project_root, "frontend", "index.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path)
    
    raise HTTPException(status_code=404, detail="文件未找到")


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "api.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
