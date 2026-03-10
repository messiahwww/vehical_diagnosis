"""
多轮对话管理器
支持追问和澄清机制
"""

import json
import os
from typing import Dict, List, Any, Optional
from datetime import datetime


class ConversationManager:
    """
    多轮对话管理器
    
    功能：
    - 管理对话历史
    - 识别信息缺口
    - 生成追问问题
    - 维护对话状态
    """
    
    def __init__(self, session_id: Optional[str] = None):
        """
        初始化对话管理器
        
        Args:
            session_id: 会话ID
        """
        self.session_id = session_id or self._generate_session_id()
        self.history: List[Dict[str, Any]] = []
        self.current_state: Dict[str, Any] = {
            "symptoms": [],
            "dtc_codes": [],
            "vehicle_info": {},
            "freeze_frame": {},
            "clarification_needed": False,
            "clarification_questions": [],
            "diagnosis_complete": False
        }
        self.pending_questions: List[str] = []
        self.context: Dict[str, Any] = {}
    
    def _generate_session_id(self) -> str:
        """生成会话ID"""
        return f"conv_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    def add_user_message(self, message: str, message_type: str = "text", 
                        data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        添加用户消息
        
        Args:
            message: 用户消息内容
            message_type: 消息类型（text, obd, symptoms, vehicle_info）
            data: 额外数据
            
        Returns:
            消息记录
        """
        msg_record = {
            "role": "user",
            "message": message,
            "type": message_type,
            "data": data or {},
            "timestamp": datetime.now().isoformat()
        }
        
        self.history.append(msg_record)
        
        # 更新当前状态
        self._update_state(message_type, data)
        
        return msg_record
    
    def add_assistant_message(self, message: str, message_type: str = "text",
                             data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        添加助手消息
        
        Args:
            message: 助手消息内容
            message_type: 消息类型（text, question, diagnosis）
            data: 额外数据
            
        Returns:
            消息记录
        """
        msg_record = {
            "role": "assistant",
            "message": message,
            "type": message_type,
            "data": data or {},
            "timestamp": datetime.now().isoformat()
        }
        
        self.history.append(msg_record)
        
        return msg_record
    
    def _update_state(self, message_type: str, data: Optional[Dict[str, Any]]):
        """更新对话状态"""
        if not data:
            return
        
        if message_type == "symptoms":
            symptoms = data.get("symptoms", [])
            if isinstance(symptoms, str):
                symptoms = [symptoms]
            self.current_state["symptoms"].extend(symptoms)
        
        elif message_type == "obd":
            dtc_codes = data.get("dtc_codes", [])
            self.current_state["dtc_codes"].extend(dtc_codes)
            
            freeze_frame = data.get("freeze_frame", {})
            if freeze_frame:
                self.current_state["freeze_frame"].update(freeze_frame)
        
        elif message_type == "vehicle_info":
            vehicle_info = data.get("vehicle_info", {})
            if vehicle_info:
                self.current_state["vehicle_info"].update(vehicle_info)
        
        elif message_type == "clarification":
            self.current_state["clarification_needed"] = True
            self.pending_questions.extend(data.get("questions", []))
    
    def get_missing_info(self) -> Dict[str, Any]:
        """
        获取缺失的信息
        
        Returns:
            缺失信息字典
        """
        missing = {
            "symptoms": len(self.current_state["symptoms"]) == 0,
            "dtc_codes": len(self.current_state["dtc_codes"]) == 0,
            "vehicle_model": not self.current_state["vehicle_info"].get("model"),
            "vehicle_mileage": not self.current_state["vehicle_info"].get("mileage")
        }
        
        return missing
    
    def get_clarification_questions(self) -> List[str]:
        """
        获取需要澄清的问题
        
        Returns:
            问题列表
        """
        questions = []
        missing = self.get_missing_info()
        
        if missing["symptoms"]:
            questions.append("请问车辆有什么具体的故障现象？比如怠速抖动、动力不足等")
        
        if missing["dtc_codes"]:
            questions.append("请问有没有读取到故障码？可以上传OBD数据或手动输入故障码")
        
        if missing["vehicle_model"]:
            questions.append("请问是哪个品牌和车型？比如大众迈腾、丰田凯美瑞等")
        
        if missing["vehicle_mileage"]:
            questions.append("请问车辆大概行驶了多少公里？")
        
        return questions
    
    def generate_next_action(self) -> Dict[str, Any]:
        """
        生成下一步行动
        
        Returns:
            下一步行动字典
        """
        missing = self.get_missing_info()
        
        if any(missing.values()):
            # 需要追问
            questions = self.get_clarification_questions()
            return {
                "action": "clarify",
                "questions": questions,
                "missing_info": missing
            }
        else:
            # 可以进行诊断
            return {
                "action": "diagnose",
                "diagnosis_data": {
                    "symptoms": self.current_state["symptoms"],
                    "dtc_codes": self.current_state["dtc_codes"],
                    "vehicle_info": self.current_state["vehicle_info"],
                    "freeze_frame": self.current_state["freeze_frame"]
                }
            }
    
    def clear_history(self):
        """清空对话历史"""
        self.history = []
        self.current_state = {
            "symptoms": [],
            "dtc_codes": [],
            "vehicle_info": {},
            "freeze_frame": {},
            "clarification_needed": False,
            "clarification_questions": [],
            "diagnosis_complete": False
        }
        self.pending_questions = []
    
    def get_summary(self) -> Dict[str, Any]:
        """
        获取对话摘要
        
        Returns:
            摘要字典
        """
        return {
            "session_id": self.session_id,
            "message_count": len(self.history),
            "symptoms": self.current_state["symptoms"],
            "dtc_codes": self.current_state["dtc_codes"],
            "vehicle_info": self.current_state["vehicle_info"],
            "has_clarification": self.current_state["clarification_needed"],
            "history": self.history[-10:]  # 最近10条消息
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "session_id": self.session_id,
            "history": self.history,
            "current_state": self.current_state,
            "pending_questions": self.pending_questions
        }
    
    def from_dict(self, data: Dict[str, Any]):
        """从字典加载"""
        self.session_id = data.get("session_id", self.session_id)
        self.history = data.get("history", [])
        self.current_state = data.get("current_state", self.current_state)
        self.pending_questions = data.get("pending_questions", [])
    
    def save(self, filepath: str = "data/conversations"):
        """保存对话"""
        os.makedirs(filepath, exist_ok=True)
        filename = f"{filepath}/{self.session_id}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
        
        return filename
    
    @classmethod
    def load(cls, session_id: str, filepath: str = "data/conversations") -> Optional['ConversationManager']:
        """加载对话"""
        filename = f"{filepath}/{session_id}.json"
        
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            manager = cls(session_id)
            manager.from_dict(data)
            return manager
        
        return None


# 使用示例
if __name__ == "__main__":
    # 创建新对话
    conv = ConversationManager()
    
    # 添加用户消息
    conv.add_user_message("车子怠速抖动", message_type="symptoms", 
                         data={"symptoms": ["怠速抖动"]})
    conv.add_user_message("大众迈腾 2019款", message_type="vehicle_info",
                         data={"vehicle_info": {"model": "大众迈腾 2019款 330TSI"}})
    
    # 检查缺失信息
    missing = conv.get_missing_info()
    print(f"缺失信息: {missing}")
    
    # 获取追问问题
    questions = conv.get_clarification_questions()
    print(f"追问问题: {questions}")
    
    # 生成下一步行动
    next_action = conv.generate_next_action()
    print(f"下一步行动: {next_action}")
    
    # 保存对话
    filename = conv.save()
    print(f"对话已保存到: {filename}")
