#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ralph Free 计划缓存
缓存相似任务的计划，提高效率
"""

import json
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path


class PlanCache:
    """计划缓存"""

    def __init__(self, skill_dir: Optional[Path] = None):
        self.skill_dir = skill_dir or Path(__file__).parent.parent
        self.cache_file = self.skill_dir / "state" / "plan_cache.json"
        self.cache: Dict[str, Any] = self._load_cache()
        self.max_cache_size = 50
        self.cache_ttl_days = 30

    def _load_cache(self) -> Dict[str, Any]:
        """加载缓存"""
        if not self.cache_file.exists():
            return {"plans": [], "metadata": {"created_at": datetime.now().isoformat()}}

        try:
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {"plans": [], "metadata": {"created_at": datetime.now().isoformat()}}

    def _save_cache(self) -> None:
        """保存缓存"""
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.cache_file, 'w', encoding='utf-8') as f:
            json.dump(self.cache, f, indent=2, ensure_ascii=False)

    def _compute_hash(self, description: str) -> str:
        """计算描述的哈希"""
        normalized = description.lower().strip()
        return hashlib.md5(normalized.encode()).hexdigest()

    def _tokenize(self, text: str) -> set:
        """分词"""
        import re
        tokens = re.findall(r'\w+', text.lower())
        return set(tokens)

    def _jaccard_similarity(self, set1: set, set2: set) -> float:
        """计算 Jaccard 相似度"""
        if not set1 or not set2:
            return 0.0
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        return intersection / union if union > 0 else 0.0

    def add(self, plan: Any) -> None:
        """添加计划到缓存"""
        description = getattr(plan, 'task_description', '')
        plan_id = getattr(plan, 'plan_id', '')

        entry = {
            "plan_id": plan_id,
            "description": description,
            "description_hash": self._compute_hash(description),
            "tokens": list(self._tokenize(description)),
            "created_at": datetime.now().isoformat(),
            "hit_count": 0
        }

        self.cache["plans"].append(entry)
        self._cleanup()
        self._save_cache()

    def find_similar(self, description: str, threshold: float = 0.7) -> Optional[Dict[str, Any]]:
        """查找相似计划"""
        target_tokens = self._tokenize(description)
        best_match = None
        best_score = 0.0

        for entry in self.cache.get("plans", []):
            entry_tokens = set(entry.get("tokens", []))
            score = self._jaccard_similarity(target_tokens, entry_tokens)

            if score > best_score and score >= threshold:
                best_score = score
                best_match = entry

        if best_match:
            best_match["hit_count"] = best_match.get("hit_count", 0) + 1
            best_match["last_hit_at"] = datetime.now().isoformat()
            self._save_cache()

        return best_match

    def _cleanup(self) -> None:
        """清理缓存"""
        plans = self.cache.get("plans", [])
        cutoff = datetime.now() - timedelta(days=self.cache_ttl_days)
        plans = [
            p for p in plans
            if datetime.fromisoformat(p.get("created_at", datetime.now().isoformat())) > cutoff
        ]
        if len(plans) > self.max_cache_size:
            plans.sort(key=lambda x: x.get("hit_count", 0), reverse=True)
            plans = plans[:self.max_cache_size]
        self.cache["plans"] = plans

    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        plans = self.cache.get("plans", [])
        total_hits = sum(p.get("hit_count", 0) for p in plans)
        return {
            "total_plans": len(plans),
            "total_hits": total_hits,
            "avg_hits_per_plan": total_hits / len(plans) if plans else 0
        }

    def clear(self) -> None:
        """清空缓存"""
        self.cache = {"plans": [], "metadata": {"created_at": datetime.now().isoformat()}}
        self._save_cache()
