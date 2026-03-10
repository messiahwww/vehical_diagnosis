"""
OBD数据解析引擎
提供OBD数据的解析、标准化和上下文提取功能
"""

import json
from typing import Dict, List, Any, Optional
from pathlib import Path


class OBDParser:
    """
    OBD数据解析引擎
    
    功能：
    - 解析原始OBD数据
    - 提取故障码(DTC)
    - 解析冻结帧数据
    - 提取车辆信息
    """
    
    def __init__(self, dtc_codes_path: str = "data/dtc_codes.json"):
        """
        初始化OBD解析器
        
        Args:
            dtc_codes_path: DTC故障码数据库路径
        """
        self.dtc_codes = self._load_dtc_codes(dtc_codes_path)
    
    def _load_dtc_codes(self, path: str) -> Dict[str, Any]:
        """加载DTC故障码数据库"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"警告: DTC数据库未找到 ({path})")
            return {"dtc_codes": []}
        except json.JSONDecodeError as e:
            print(f"错误: DTC数据库格式错误 ({e})")
            return {"dtc_codes": []}
    
    def parse(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        解析原始OBD数据
        
        Args:
            raw_data: 原始OBD数据字典
            
        Returns:
            结构化的诊断上下文
        """
        context = {
            "dtc_codes": self._extract_dtc_codes(raw_data),
            "freeze_frame": self._extract_freeze_frame(raw_data),
            "vehicle_info": self._extract_vehicle_info(raw_data),
            "dtc_details": self._get_dtc_details(raw_data.get("dtc_codes", []))
        }
        
        return context
    
    def _extract_dtc_codes(self, raw_data: Dict[str, Any]) -> List[str]:
        """
        提取DTC故障码
        
        Args:
            raw_data: 原始OBD数据
            
        Returns:
            故障码列表
        """
        dtc_codes = []
        
        # 从不同可能的字段提取
        if "dtc_codes" in raw_data:
            dtc_codes.extend(raw_data["dtc_codes"])
        elif "dtc" in raw_data:
            dtc_codes.extend(raw_data["dtc"])
        elif "codes" in raw_data:
            dtc_codes.extend(raw_data["codes"])
        
        # 标准化故障码格式
        dtc_codes = [code.upper() for code in dtc_codes if self._is_valid_dtc(code)]
        
        return dtc_codes
    
    def _is_valid_dtc(self, code: str) -> bool:
        """
        验证DTC格式
        
        Args:
            code: 故障码
            
        Returns:
            是否为有效的DTC格式
        """
        if not code:
            return False
        
        code = code.upper().strip()
        
        # OBD-II标准格式: P0xxx, P1xxx, P2xxx, P3xxx
        # B0xxx, B1xxx, B2xxx, B3xxx (车身)
        # C0xxx, C1xxx, C2xxx, C3xxx (底盘)
        # U0xxx, U1xxx, U2xxx, U3xxx (网络)
        
        import re
        pattern = r'^[PBCU]\d{4}$'
        return bool(re.match(pattern, code))
    
    def _extract_freeze_frame(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        提取冻结帧数据
        
        Args:
            raw_data: 原始OBD数据
            
        Returns:
            冻结帧数据字典
        """
        freeze_frame = {}
        
        # 从不同可能的字段提取
        if "freeze_frame" in raw_data:
            freeze_frame = raw_data["freeze_frame"]
        elif "data" in raw_data:
            freeze_frame = raw_data["data"]
        elif "params" in raw_data:
            freeze_frame = raw_data["params"]
        
        # 标准化字段名
        normalized = {}
        for key, value in freeze_frame.items():
            key_lower = key.lower().replace(" ", "_").replace("-", "_")
            
            # 常见字段映射
            field_map = {
                "engine_temp": ["engine_temperature", " coolant_temp", "水温"],
                "rpm": ["engine_rpm", "转速", "转速r/min"],
                "maf_rate": ["maf", "空气流量", "maf_voltage"],
                "fuel_trim_short": ["short_term_fuel_trim", "短期燃油修正"],
                "fuel_trim_long": ["long_term_fuel_trim", "长期燃油修正"],
                "vehicle_speed": ["speed", "车速", "vehicle_speed_kmh"],
                "throttle_position": ["throttle", "节气门", "节气门开度"],
                "intake_air_temp": ["iat", "进气温度", "intake_temp"],
                "battery_voltage": ["battery", "电瓶电压", "电压"]
            }
            
            for standard_name, variants in field_map.items():
                if key_lower in variants or any(v in key_lower for v in variants):
                    normalized[standard_name] = value
                    break
            else:
                normalized[key_lower] = value
        
        return normalized
    
    def _extract_vehicle_info(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        提取车辆信息
        
        Args:
            raw_data: 原始OBD数据
            
        Returns:
            车辆信息字典
        """
        vehicle_info = {}
        
        # 从不同可能的字段提取
        if "vehicle_info" in raw_data:
            vehicle_info = raw_data["vehicle_info"]
        elif "vehicle" in raw_data:
            vehicle_info = raw_data["vehicle"]
        elif "car_info" in raw_data:
            vehicle_info = raw_data["car_info"]
        
        # 标准化字段名
        normalized = {}
        for key, value in vehicle_info.items():
            key_lower = key.lower().replace(" ", "_").replace("-", "_")
            
            field_map = {
                "vin": ["vin", "车辆识别码", "车架号"],
                "mileage": ["mileage", "里程", "公里数", "行驶里程"],
                "model": ["model", "车型", "车系"],
                "brand": ["brand", "品牌", "制造商"],
                "year": ["year", "年份", "年款"],
                "engine_code": ["engine", "发动机型号", "发动机代码"],
                "transmission": ["transmission", "变速箱", "变速器"]
            }
            
            for standard_name, variants in field_map.items():
                if key_lower in variants or any(v in key_lower for v in variants):
                    normalized[standard_name] = value
                    break
            else:
                normalized[key_lower] = value
        
        return normalized
    
    def _get_dtc_details(self, dtc_codes: List[str]) -> List[Dict[str, Any]]:
        """
        获取故障码详细信息
        
        Args:
            dtc_codes: 故障码列表
            
        Returns:
            故障码详细信息列表
        """
        details = []
        
        for code in dtc_codes:
            code_upper = code.upper()
            
            # 在DTC数据库中查找
            for dtc in self.dtc_codes.get("dtc_codes", []):
                if dtc.get("code", "").upper() == code_upper:
                    details.append({
                        "code": code_upper,
                        "name": dtc.get("name", ""),
                        "system": dtc.get("system", ""),
                        "description": dtc.get("description", ""),
                        "symptoms": dtc.get("symptoms", []),
                        "possible_causes": dtc.get("possible_causes", []),
                        "diagnosis_steps": dtc.get("diagnosis_steps", []),
                        "solutions": dtc.get("solutions", [])
                    })
                    break
            else:
                # 未找到详细信息，返回基础信息
                details.append({
                    "code": code_upper,
                    "name": "未知故障码",
                    "system": "未知",
                    "description": f"未在数据库中找到代码 {code_upper} 的详细信息",
                    "symptoms": [],
                    "possible_causes": [],
                    "diagnosis_steps": [],
                    "solutions": []
                })
        
        return details
    
    def parse_symptoms_from_dtc(self, dtc_codes: List[str]) -> List[str]:
        """
        从DTC码推断故障现象
        
        Args:
            dtc_codes: 故障码列表
            
        Returns:
            故障现象列表
        """
        symptoms = []
        
        for code in dtc_codes:
            for dtc in self.dtc_codes.get("dtc_codes", []):
                if dtc.get("code", "").upper() == code.upper():
                    symptoms.extend(dtc.get("symptoms", []))
        
        # 去重
        return list(set(symptoms))
    
    def get_system_from_dtc(self, dtc_code: str) -> str:
        """
        从DTC码获取故障系统
        
        Args:
            dtc_code: 故障码
            
        Returns:
            故障系统名称
        """
        code_upper = dtc_code.upper()
        
        # OBD-II标准：第一个字母表示系统
        system_map = {
            "P": "动力系统",
            "B": "车身系统",
            "C": "底盘系统",
            "U": "网络系统"
        }
        
        if code_upper and code_upper[0] in system_map:
            return system_map[code_upper[0]]
        
        return "未知系统"


# 使用示例
if __name__ == "__main__":
    parser = OBDParser()
    
    # 示例数据
    raw_data = {
        "dtc_codes": ["P0171", "P0300"],
        "freeze_frame": {
            "engine_temp": 95,
            "rpm": 1200,
            "maf_rate": 2.1,
            "fuel_trim_short": 12.5
        },
        "vehicle_info": {
            "vin": "LSVAB2A12M1234567",
            "mileage": 85000,
            "model": "大众迈腾 2019款 330TSI"
        }
    }
    
    result = parser.parse(raw_data)
    
    print("=== OBD解析结果 ===")
    print(f"故障码: {result['dtc_codes']}")
    print(f"冻结帧: {result['freeze_frame']}")
    print(f"车辆信息: {result['vehicle_info']}")
    print(f"故障码详情: {json.dumps(result['dtc_details'], ensure_ascii=False, indent=2)}")
