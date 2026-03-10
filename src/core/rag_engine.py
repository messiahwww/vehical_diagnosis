"""
RAG检索引擎
结合FAISS向量检索和DTC知识库
"""

import os
import json
import faiss
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class RAGEngine:
    """
    RAG检索引擎
    
    功能：
    - 加载和管理向量数据库
    - 执行相似性检索
    - 结合DTC知识库增强检索
    """
    
    def __init__(
        self,
        embedding_service=None,
        index_path: str = "data/repair_cases/faiss_index",
        cases_path: str = "data/repair_cases"
    ):
        """
        初始化RAG引擎
        
        Args:
            embedding_service: 嵌入服务实例
            index_path: FAISS索引路径
            cases_path: 案例数据路径
        """
        # 延迟导入以避免循环依赖
        from .langchain_integration import EmbeddingService
        
        self.embedding_service = embedding_service or EmbeddingService()
        self.index_path = index_path
        self.cases_path = cases_path
        
        self.index = None
        self.cases = []
        self.id_to_case = {}
        self.loaded = False
    
    def load_data(self) -> bool:
        """
        加载数据和索引
        
        Returns:
            是否加载成功
        """
        try:
            # 加载案例数据
            self._load_cases()
            
            # 加载或创建FAISS索引
            if self._load_index():
                self.loaded = True
                return True
            else:
                # 如果索引不存在，创建新的
                self._create_index()
                self.loaded = True
                return True
                
        except Exception as e:
            print(f"加载数据失败: {e}")
            return False
    
    def _load_cases(self):
        """加载维修案例数据"""
        cases_file = os.path.join(self.cases_path, "cases.json")
        
        if os.path.exists(cases_file):
            with open(cases_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.cases = data.get("cases", [])
                
                # 建立ID映射
                for i, case in enumerate(self.cases):
                    self.id_to_case[i] = case
        else:
            # 创建示例数据
            self.cases = self._create_sample_cases()
            self._save_cases()
    
    def _create_sample_cases(self) -> List[Dict[str, Any]]:
        """创建示例维修案例"""
        return [
            {
                "case_id": "CASE_001",
                "vehicle": {"brand": "大众", "model": "迈腾", "engine": "EA888"},
                "symptoms": ["怠速抖动", "冷启动困难"],
                "dtc": ["P0301", "P0302"],
                "root_cause": "点火线圈老化",
                "solution": "更换1-2缸点火线圈",
                "parts": ["点火线圈 ×2", "火花塞 ×4"],
                "cost": {"parts": 680, "labor": 200, "total": 880},
                "mileage_range": [70000, 100000],
                "verified": True
            },
            {
                "case_id": "CASE_002",
                "vehicle": {"brand": "大众", "model": "迈腾", "engine": "EA888"},
                "symptoms": ["动力不足", "加速无力"],
                "dtc": ["P0171"],
                "root_cause": "MAF传感器脏污",
                "solution": "清洁MAF传感器",
                "parts": ["MAF传感器清洗液"],
                "cost": {"parts": 50, "labor": 100, "total": 150},
                "mileage_range": [50000, 80000],
                "verified": True
            },
            {
                "case_id": "CASE_003",
                "vehicle": {"brand": "大众", "model": "迈腾", "engine": "EA888"},
                "symptoms": ["发动机抖动", "油耗增加"],
                "dtc": ["P0300"],
                "root_cause": "火花塞老化",
                "solution": "更换全部火花塞",
                "parts": ["火花塞 ×4"],
                "cost": {"parts": 400, "labor": 150, "total": 550},
                "mileage_range": [60000, 90000],
                "verified": True
            },
            {
                "case_id": "CASE_004",
                "vehicle": {"brand": "丰田", "model": "凯美瑞", "engine": "Dynamic Force"},
                "symptoms": ["变速箱换挡顿挫", "加速无力"],
                "dtc": ["P0700"],
                "root_cause": "变速箱油变质",
                "solution": "更换变速箱油和滤网",
                "parts": ["变速箱油 ×1", "滤网 ×1"],
                "cost": {"parts": 800, "labor": 500, "total": 1300},
                "mileage_range": [60000, 100000],
                "verified": True
            },
            {
                "case_id": "CASE_005",
                "vehicle": {"brand": "本田", "model": "雅阁", "engine": "K20C"},
                "symptoms": ["冷启动困难", "怠速不稳"],
                "dtc": ["P0500"],
                "root_cause": "车速传感器故障",
                "solution": "更换车速传感器",
                "parts": ["车速传感器 ×1"],
                "cost": {"parts": 300, "labor": 150, "total": 450},
                "mileage_range": [80000, 120000],
                "verified": True
            }
        ]
    
    def _save_cases(self):
        """保存案例数据"""
        os.makedirs(self.cases_path, exist_ok=True)
        cases_file = os.path.join(self.cases_path, "cases.json")
        
        with open(cases_file, 'w', encoding='utf-8') as f:
            json.dump({"cases": self.cases}, f, ensure_ascii=False, indent=2)
    
    def _create_index(self):
        """创建FAISS索引"""
        print("正在创建FAISS索引...")
        
        # 为每个案例创建向量
        embeddings = []
        for case in self.cases:
            # 构建检索文本
            text = self._build_search_text(case)
            embedding = self.embedding_service.embed_text(text)
            embeddings.append(embedding)
        
        # 转换为numpy数组
        embeddings_np = np.array(embeddings).astype('float32')
        
        # 创建FAISS索引
        dimension = len(embeddings[0]) if embeddings else 1024
        self.index = faiss.IndexFlatL2(dimension)
        
        # 添加向量到索引
        self.index.add(embeddings_np)
        
        # 保存索引
        self._save_index()
        
        print(f"索引创建完成，共 {len(self.cases)} 个案例")
    
    def _build_search_text(self, case: Dict[str, Any]) -> str:
        """构建检索文本"""
        parts = []
        
        # 车辆信息
        vehicle = case.get("vehicle", {})
        parts.append(f"品牌: {vehicle.get('brand', '')}")
        parts.append(f"车型: {vehicle.get('model', '')}")
        parts.append(f"发动机: {vehicle.get('engine', '')}")
        
        # 故障现象
        symptoms = case.get("symptoms", [])
        parts.append(f"症状: {' '.join(symptoms)}")
        
        # 故障码
        dtc = case.get("dtc", [])
        parts.append(f"故障码: {' '.join(dtc)}")
        
        # 根因
        root_cause = case.get("root_cause", "")
        parts.append(f"根因: {root_cause}")
        
        # 解决方案
        solution = case.get("solution", "")
        parts.append(f"方案: {solution}")
        
        return " ".join(parts)
    
    def _save_index(self):
        """保存FAISS索引"""
        os.makedirs(self.index_path, exist_ok=True)
        index_file = os.path.join(self.index_path, "index.faiss")
        id_map_file = os.path.join(self.index_path, "id_map.json")
        
        faiss.write_index(self.index, index_file)
        
        with open(id_map_file, 'w', encoding='utf-8') as f:
            json.dump(self.id_to_case, f, ensure_ascii=False, indent=2)
    
    def _load_index(self) -> bool:
        """加载FAISS索引"""
        index_file = os.path.join(self.index_path, "index.faiss")
        id_map_file = os.path.join(self.index_path, "id_map.json")
        
        if os.path.exists(index_file) and os.path.exists(id_map_file):
            try:
                self.index = faiss.read_index(index_file)
                
                with open(id_map_file, 'r', encoding='utf-8') as f:
                    self.id_to_case = json.load(f)
                
                # 重建cases列表
                self.cases = list(self.id_to_case.values())
                
                print(f"索引加载完成，共 {len(self.cases)} 个案例")
                return True
            except Exception as e:
                print(f"索引加载失败: {e}")
                return False
        else:
            return False
    
    def retrieve(
        self,
        query: str,
        k: int = 5,
        min_score: float = 0.0
    ) -> List[Tuple[Dict[str, Any], float]]:
        """
        检索相似案例
        
        Args:
            query: 查询文本
            k: 返回结果数量
            min_score: 最小相似度阈值
            
        Returns:
            (案例, 相似度)元组列表
        """
        if not self.index or not self.cases:
            return []
        
        # 生成查询向量
        query_embedding = self.embedding_service.embed_text(query)
        query_np = np.array([query_embedding]).astype('float32')
        
        # 搜索
        distances, indices = self.index.search(query_np, k)
        
        # 转换为相似度（L2距离转相似度）
        results = []
        for i, idx in enumerate(indices[0]):
            if idx >= 0 and idx < len(self.cases):
                distance = distances[0][i]
                similarity = 1.0 / (1.0 + distance)  # 转换为相似度
                
                if similarity >= min_score:
                    case = self.cases[idx]
                    results.append((case, similarity))
        
        # 按相似度排序
        results.sort(key=lambda x: x[1], reverse=True)
        
        return results
    
    def retrieve_by_dtc(
        self,
        dtc_codes: List[str],
        k: int = 3
    ) -> List[Dict[str, Any]]:
        """
        根据DTC码检索案例
        
        Args:
            dtc_codes: 故障码列表
            k: 返回结果数量
            
        Returns:
            案例列表
        """
        # 构建DTC查询
        dtc_query = " ".join(dtc_codes)
        results = self.retrieve(dtc_query, k)
        
        return [case for case, _ in results]
    
    def retrieve_by_symptoms(
        self,
        symptoms: List[str],
        k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        根据症状检索案例
        
        Args:
            symptoms: 症状列表
            k: 返回结果数量
            
        Returns:
            案例列表
        """
        # 构建症状查询
        symptoms_query = " ".join(symptoms)
        results = self.retrieve(symptoms_query, k)
        
        return [case for case, _ in results]
    
    def add_case(self, case: Dict[str, Any]) -> bool:
        """
        添加新案例
        
        Args:
            case: 新案例
            
        Returns:
            是否成功
        """
        try:
            # 添加到案例列表
            case_id = f"CASE_{len(self.cases):03d}"
            case["case_id"] = case_id
            self.cases.append(case)
            self.id_to_case[len(self.cases) - 1] = case
            
            # 更新索引
            text = self._build_search_text(case)
            embedding = self.embedding_service.embed_text(text)
            embedding_np = np.array([embedding]).astype('float32')
            
            self.index.add(embedding_np)
            
            # 保存
            self._save_index()
            self._save_cases()
            
            return True
            
        except Exception as e:
            print(f"添加案例失败: {e}")
            return False
    
    def get_case_by_id(self, case_id: str) -> Optional[Dict[str, Any]]:
        """
        根据ID获取案例
        
        Args:
            case_id: 案例ID
            
        Returns:
            案例或None
        """
        for case in self.cases:
            if case.get("case_id") == case_id:
                return case
        return None
    
    def get_all_cases(self) -> List[Dict[str, Any]]:
        """获取所有案例"""
        return self.cases
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "total_cases": len(self.cases),
            "embedding_dimension": self.index.d if self.index else 0,
            "cases_by_brand": self._get_cases_by_brand()
        }
    
    def _get_cases_by_brand(self) -> Dict[str, int]:
        """按品牌统计案例"""
        brand_count = {}
        for case in self.cases:
            brand = case.get("vehicle", {}).get("brand", "未知")
            brand_count[brand] = brand_count.get(brand, 0) + 1
        return brand_count


# 使用示例
if __name__ == "__main__":
    try:
        engine = RAGEngine()
        
        if engine.load_data():
            print("=== RAG引擎加载成功 ===")
            print(f"案例数量: {engine.get_statistics()['total_cases']}")
            
            # 测试检索
            query = "大众迈腾 怠速抖动"
            results = engine.retrieve(query, k=3)
            
            print(f"\n=== 检索结果: '{query}' ===")
            for i, (case, score) in enumerate(results, 1):
                print(f"\n{i}. 相似度: {score:.3f}")
                print(f"   根因: {case.get('root_cause', '未知')}")
                print(f"   方案: {case.get('solution', '未知')}")
                print(f"   费用: {case.get('cost', {}).get('total', 0)}元")
        else:
            print("RAG引擎加载失败")
            
    except Exception as e:
        print(f"测试失败: {e}")
        print("请先设置 SILICONFLOW_API_KEY 环境变量")
