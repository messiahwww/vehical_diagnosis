"""
LangChain集成模块
封装硅基流动Qwen3-8B和BGE-M3 API
"""

import os
import requests
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class QwenLLM:
    """
    硅基流动Qwen3-8B大模型封装
    
    功能：
    - 调用Qwen3-8B进行推理
    - 支持自定义Prompt
    - 返回结构化诊断结果
    """
    
    def __init__(self, model_name: str = "qwen3-8b", api_key: Optional[str] = None):
        """
        初始化Qwen大模型
        
        Args:
            model_name: 模型名称
            api_key: 硅基流动API密钥
        """
        self.model_name = model_name
        self.api_key = api_key or os.getenv("SILICONFLOW_API_KEY")
        
        if not self.api_key:
            raise ValueError("未提供API密钥，请设置 SILICONFLOW_API_KEY 环境变量")
        
        # 硅基流动API端点
        self.base_url = "https://api.siliconflow.cn/v1"
        
        # 硅基流动模型名称映射
        self.model_mapping = {
            "qwen3-8b": "Qwen/Qwen3-8B",
            "qwen2.5-7b": "Qwen/Qwen2.5-7B",
            "qwen2-7b": "Qwen/Qwen2-7B",
            "qwen1.5-7b": "Qwen/Qwen1.5-7B"
        }
        
        # 获取实际模型名称
        self.actual_model_name = self.model_mapping.get(self.model_name, self.model_name)
    
    def generate_diagnosis(
        self,
        symptoms: str,
        dtc_codes: List[str],
        vehicle_info: Dict[str, Any],
        freeze_frame: Optional[Dict[str, Any]] = None,
        max_cases: int = 5
    ) -> Dict[str, Any]:
        """
        生成诊断报告
        
        Args:
            symptoms: 故障现象描述
            dtc_codes: 故障码列表
            vehicle_info: 车辆信息
            freeze_frame: 冻结帧数据
            max_cases: 最多使用的案例数
            
        Returns:
            诊断报告字典
        """
        # 构建Prompt
        prompt = self._build_diagnosis_prompt(
            symptoms=symptoms,
            dtc_codes=dtc_codes,
            vehicle_info=vehicle_info,
            freeze_frame=freeze_frame
        )
        
        # 调用LLM
        try:
            response = self._call_api(prompt)
            return {
                "success": True,
                "diagnosis": response,
                "model": self.model_name
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "model": self.model_name
            }
    
    def _call_api(self, prompt: str) -> str:
        """
        调用硅基流动API
        
        Args:
            prompt: 提示词
            
        Returns:
            API响应文本
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.actual_model_name,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一位资深汽车维修技师，拥有20年经验。请分析车辆故障信息并生成诊断报告。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.7,
            "max_tokens": 2000
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60
            )
            
            # 打印详细错误信息
            if not response.ok:
                error_data = response.json()
                print(f"API错误: {response.status_code}")
                print(f"错误详情: {error_data}")
                raise Exception(f"API调用失败: {response.status_code} - {error_data}")
            
            data = response.json()
            return data["choices"][0]["message"]["content"]
            
        except Exception as e:
            raise Exception(f"API调用失败: {str(e)}")
    
    def _build_diagnosis_prompt(
        self,
        symptoms: str,
        dtc_codes: List[str],
        vehicle_info: Dict[str, Any],
        freeze_frame: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        构建诊断Prompt
        
        Args:
            symptoms: 故障现象
            dtc_codes: 故障码
            vehicle_info: 车辆信息
            freeze_frame: 冻结帧
            
        Returns:
            Prompt字符串
        """
        # 构建车辆信息部分
        vehicle_part = f"""- 车型：{vehicle_info.get('model', '未知')}
- 里程：{vehicle_info.get('mileage', '未知')}km
- VIN：{vehicle_info.get('vin', '未知')}"""
        
        # 构建OBD数据部分
        obd_part = f"""【故障码】
{', '.join(dtc_codes) if dtc_codes else '无'}"""
        
        if freeze_frame:
            obd_part += "\n\n【冻结帧数据】\n"
            for key, value in freeze_frame.items():
                obd_part += f"- {key}: {value}\n"
        
        # 构建完整的Prompt
        prompt = f"""你是一位资深汽车维修技师，拥有20年经验。请分析以下车辆故障信息并生成诊断报告：

【车辆信息】
{vehicle_part}

【故障现象】
{symptoms}

【OBD数据】
{obd_part}

请按以下步骤思考并生成诊断报告：

1. **识别关键症状特征**
   - 提取症状中的关键信息
   - 分析症状之间的关联

2. **结合OBD数据定位可疑系统**
   - 根据故障码判断可能的系统
   - 分析冻结帧数据辅助判断

3. **列出3个最可能的故障根因（按概率排序）**
   - 每个根因给出概率估计
   - 说明判断依据

4. **每个根因给出验证方法**
   - 具体的检测步骤
   - 预期的检测结果

5. **提供维修方案**
   - 需要更换的配件及参考价格
   - 预估工时
   - 总费用估算

6. **风险提示**
   - 安全风险
   - 扩大故障的风险

请以Markdown格式输出诊断报告，使用以下模板：

【智能诊断报告】
━━━━━━━━━━━━━━━━━━━━
车辆：{vehicle_info.get('model', '未知')} | 里程：{vehicle_info.get('mileage', '未知')}km
━━━━━━━━━━━━━━━━━━━━

【主要故障】
...

【根因分析】
1. 【XX%】...
2. 【XX%】...
3. 【XX%】...

【维修方案】
...

【风险提示】
...

【费用估算】
...
"""
        
        return prompt
    
    def generate_simple_response(self, user_query: str) -> str:
        """
        生成简单响应
        
        Args:
            user_query: 用户问题
            
        Returns:
            响应文本
        """
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.actual_model_name,
                "messages": [
                    {
                        "role": "user",
                        "content": user_query
                    }
                ],
                "temperature": 0.7
            }
            
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            data = response.json()
            return data["choices"][0]["message"]["content"]
            
        except Exception as e:
            return f"错误：{str(e)}"


class EmbeddingService:
    """
    嵌入模型服务（硅基流动BGE-M3）
    
    功能：
    - 将文本转换为向量
    - 支持硅基流动API
    """
    
    def __init__(self, model_name: str = "BAAI/bge-m3", api_key: Optional[str] = None):
        """
        初始化嵌入服务
        
        Args:
            model_name: 模型名称
            api_key: 硅基流动API密钥
        """
        self.model_name = model_name
        self.api_key = api_key or os.getenv("SILICONFLOW_API_KEY")
        
        if not self.api_key:
            raise ValueError("未提供API密钥，请设置 SILICONFLOW_API_KEY 环境变量")
        
        # 硅基流动API端点
        self.base_url = "https://api.siliconflow.cn/v1"
    
    def embed_text(self, text: str) -> List[float]:
        """
        将文本转换为向量
        
        Args:
            text: 输入文本
            
        Returns:
            向量列表
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model_name,
            "input": text
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/embeddings",
                headers=headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            data = response.json()
            return data["data"][0]["embedding"]
        
        except Exception as e:
            print(f"嵌入API调用失败: {e}")
            return [0.0] * 1024  # 返回零向量作为fallback
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        批量转换文本为向量
        
        Args:
            texts: 文本列表
            
        Returns:
            向量列表
        """
        return [self.embed_text(text) for text in texts]


# 使用示例
if __name__ == "__main__":
    # 测试LLM
    try:
        llm = QwenLLM()
        
        result = llm.generate_diagnosis(
            symptoms="怠速抖动，冷启动困难",
            dtc_codes=["P0301", "P0302"],
            vehicle_info={
                "model": "大众迈腾 2019款 330TSI",
                "mileage": 85000,
                "vin": "LSVAB2A12M1234567"
            },
            freeze_frame={
                "engine_temp": 95,
                "rpm": 800,
                "fuel_trim_short": 15.0
            }
        )
        
        print("=== 诊断结果 ===")
        print(result["diagnosis"] if result["success"] else result["error"])
        
    except Exception as e:
        print(f"测试失败: {e}")
        print("请先设置 SILICONFLOW_API_KEY 环境变量")
