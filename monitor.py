#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Token智能监控 - 实时监控中心
Token Monitor - Real-time Monitoring Center

7×24小时Token消费监控，实时仪表盘，异常告警
"""

import json
import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, asdict
from enum import Enum
import statistics


class AlertSeverity(Enum):
    """告警级别"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertStatus(Enum):
    """告警状态"""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


@dataclass
class MetricPoint:
    """指标点"""
    timestamp: float
    value: float
    labels: Dict[str, str]


@dataclass
class Alert:
    """告警"""
    id: str
    rule_name: str
    severity: AlertSeverity
    message: str
    timestamp: float
    status: AlertStatus
    value: float
    threshold: float
    acknowledged_by: Optional[str] = None
    resolved_at: Optional[float] = None


@dataclass
class ConsumptionSnapshot:
    """消费快照"""
    timestamp: float
    total_tokens: int
    total_cost: float
    request_count: int
    error_count: int
    avg_latency_ms: float
    top_models: List[Dict]
    top_tasks: List[Dict]


class TokenMonitor:
    """Token智能监控"""
    
    def __init__(self, config_path: str = "config.json"):
        """初始化"""
        self.config = self._load_config(config_path)
        self.metrics: Dict[str, List[MetricPoint]] = {
            "cost": [],
            "tokens": [],
            "requests": [],
            "errors": [],
            "latency": []
        }
        self.alerts: List[Alert] = []
        self.alert_rules: List[Dict] = []
        self.callbacks: List[Callable] = []
        self.lock = threading.Lock()
        self.running = False
        self.monitor_thread = None
        
        self._load_alert_rules()
    
    def _load_config(self, path: str) -> Dict:
        """加载配置"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return self._default_config()
    
    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            "monitoring": {"check_interval": 60},
            "thresholds": {
                "hourly_warning": 10,
                "hourly_critical": 50
            }
        }
    
    def _load_alert_rules(self):
        """加载告警规则"""
        self.alert_rules = self.config.get("alerts", {}).get("rules", [])
    
    def start(self):
        """启动监控"""
        if self.running:
            return
        
        self.running = True
        interval = self.config.get("monitoring", {}).get("check_interval", 60)
        
        def monitor_loop():
            while self.running:
                self._check_alerts()
                time.sleep(interval)
        
        self.monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        self.monitor_thread.start()
        print(f"✅ 监控已启动，检查间隔: {interval}秒")
    
    def stop(self):
        """停止监控"""
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        print("⏹️ 监控已停止")
    
    def record_consumption(self, model: str, tokens: int, cost: float, 
                          task_type: str, latency_ms: int, error: bool = False):
        """
        记录消费数据
        
        Args:
            model: 模型名称
            tokens: Token数量
            cost: 成本
            task_type: 任务类型
            latency_ms: 延迟(毫秒)
            error: 是否错误
        """
        timestamp = time.time()
        labels = {"model": model, "task_type": task_type}
        
        with self.lock:
            self.metrics["cost"].append(MetricPoint(timestamp, cost, labels))
            self.metrics["tokens"].append(MetricPoint(timestamp, tokens, labels))
            self.metrics["requests"].append(MetricPoint(timestamp, 1, labels))
            self.metrics["latency"].append(MetricPoint(timestamp, latency_ms, labels))
            
            if error:
                self.metrics["errors"].append(MetricPoint(timestamp, 1, labels))
        
        # 实时检查
        self._check_realtime_thresholds(cost)
    
    def _check_realtime_thresholds(self, cost: float):
        """检查实时阈值"""
        thresholds = self.config.get("thresholds", {})
        
        # 检查小时阈值
        hourly_cost = self.get_hourly_cost()
        if hourly_cost > thresholds.get("hourly_critical", 50):
            self._create_alert("hourly_limit", AlertSeverity.CRITICAL, 
                             f"小时消费 ¥{hourly_cost:.2f} 超过临界值 ¥{thresholds.get('hourly_critical')}",
                             hourly_cost, thresholds.get("hourly_critical"))
        elif hourly_cost > thresholds.get("hourly_warning", 10):
            self._create_alert("hourly_limit", AlertSeverity.WARNING,
                             f"小时消费 ¥{hourly_cost:.2f} 超过警告值 ¥{thresholds.get('hourly_warning')}",
                             hourly_cost, thresholds.get("hourly_warning"))
    
    def _check_alerts(self):
        """检查告警规则"""
        for rule in self.alert_rules:
            try:
                self._evaluate_rule(rule)
            except Exception as e:
                print(f"告警规则执行失败 {rule.get('name')}: {e}")
    
    def _evaluate_rule(self, rule: Dict):
        """评估告警规则"""
        condition = rule.get("condition", "")
        
        # 解析条件 (简化实现)
        if "hourly_cost" in condition:
            hourly_cost = self.get_hourly_cost()
            threshold = float(condition.split(">")[1].strip())
            
            if hourly_cost > threshold:
                self._create_alert(
                    rule.get("name"),
                    AlertSeverity(rule.get("severity", "warning")),
                    f"小时消费 ¥{hourly_cost:.2f} 超过阈值 ¥{threshold}",
                    hourly_cost,
                    threshold,
                    rule.get("cooldown", 3600)
                )
        
        elif "daily_cost" in condition:
            daily_cost = self.get_daily_cost()
            threshold = float(condition.split(">")[1].strip())
            
            if daily_cost > threshold:
                self._create_alert(
                    rule.get("name"),
                    AlertSeverity(rule.get("severity", "critical")),
                    f"日消费 ¥{daily_cost:.2f} 超过阈值 ¥{threshold}",
                    daily_cost,
                    threshold,
                    rule.get("cooldown", 86400)
                )
    
    def _create_alert(self, rule_name: str, severity: AlertSeverity, 
                     message: str, value: float, threshold: float, cooldown: int = 3600):
        """创建告警"""
        # 检查冷却期
        now = time.time()
        recent_alerts = [a for a in self.alerts 
                        if a.rule_name == rule_name 
                        and a.status != AlertStatus.RESOLVED
                        and now - a.timestamp < cooldown]
        
        if recent_alerts:
            return recent_alerts[0]  # 返回最近的告警而不是None
        
        alert = Alert(
            id=f"ALT{int(now)}{hash(message) % 10000:04d}",
            rule_name=rule_name,
            severity=severity,
            message=message,
            timestamp=now,
            status=AlertStatus.ACTIVE,
            value=value,
            threshold=threshold
        )
        
        self.alerts.append(alert)
        
        # 触发回调
        for callback in self.callbacks:
            try:
                callback(alert)
            except:
                pass
        
        return alert
    
    def get_hourly_cost(self) -> float:
        """获取小时消费"""
        one_hour_ago = time.time() - 3600
        with self.lock:
            return sum(m.value for m in self.metrics["cost"] if m.timestamp > one_hour_ago)
    
    def get_daily_cost(self) -> float:
        """获取日消费"""
        one_day_ago = time.time() - 86400
        with self.lock:
            return sum(m.value for m in self.metrics["cost"] if m.timestamp > one_day_ago)
    
    def get_current_snapshot(self) -> ConsumptionSnapshot:
        """获取当前消费快照"""
        one_hour_ago = time.time() - 3600
        
        with self.lock:
            recent_costs = [m for m in self.metrics["cost"] if m.timestamp > one_hour_ago]
            recent_tokens = [m for m in self.metrics["tokens"] if m.timestamp > one_hour_ago]
            recent_requests = [m for m in self.metrics["requests"] if m.timestamp > one_hour_ago]
            recent_errors = [m for m in self.metrics["errors"] if m.timestamp > one_hour_ago]
            recent_latencies = [m for m in self.metrics["latency"] if m.timestamp > one_hour_ago]
        
        # 统计模型使用情况
        model_stats = {}
        for m in recent_costs:
            model = m.labels.get("model", "unknown")
            model_stats[model] = model_stats.get(model, 0) + m.value
        
        top_models = [
            {"model": k, "cost": round(v, 2)}
            for k, v in sorted(model_stats.items(), key=lambda x: x[1], reverse=True)[:5]
        ]
        
        # 统计任务类型
        task_stats = {}
        for m in recent_costs:
            task = m.labels.get("task_type", "unknown")
            task_stats[task] = task_stats.get(task, 0) + m.value
        
        top_tasks = [
            {"task": k, "cost": round(v, 2)}
            for k, v in sorted(task_stats.items(), key=lambda x: x[1], reverse=True)[:5]
        ]
        
        # 计算平均延迟
        avg_latency = statistics.mean([m.value for m in recent_latencies]) if recent_latencies else 0
        
        return ConsumptionSnapshot(
            timestamp=time.time(),
            total_tokens=int(sum(m.value for m in recent_tokens)),
            total_cost=round(sum(m.value for m in recent_costs), 2),
            request_count=len(recent_requests),
            error_count=len(recent_errors),
            avg_latency_ms=round(avg_latency, 1),
            top_models=top_models,
            top_tasks=top_tasks
        )
    
    def get_metrics_history(self, metric_type: str, hours: int = 24) -> List[Dict]:
        """
        获取指标历史
        
        Args:
            metric_type: 指标类型 (cost/tokens/requests/errors/latency)
            hours: 小时数
        
        Returns:
            指标历史列表
        """
        cutoff = time.time() - hours * 3600
        
        with self.lock:
            points = [m for m in self.metrics.get(metric_type, []) if m.timestamp > cutoff]
        
        return [
            {
                "timestamp": p.timestamp,
                "datetime": datetime.fromtimestamp(p.timestamp).strftime("%Y-%m-%d %H:%M"),
                "value": p.value,
                "labels": p.labels
            }
            for p in points
        ]
    
    def get_active_alerts(self) -> List[Alert]:
        """获取活跃告警"""
        return [a for a in self.alerts if a.status == AlertStatus.ACTIVE]
    
    def get_alert_history(self, hours: int = 24) -> List[Alert]:
        """获取告警历史"""
        cutoff = time.time() - hours * 3600
        return [a for a in self.alerts if a.timestamp > cutoff]
    
    def acknowledge_alert(self, alert_id: str, user: str) -> Optional[Alert]:
        """确认告警"""
        for alert in self.alerts:
            if alert.id == alert_id:
                alert.status = AlertStatus.ACKNOWLEDGED
                alert.acknowledged_by = user
                return alert
        return None
    
    def resolve_alert(self, alert_id: str) -> Optional[Alert]:
        """解决告警"""
        for alert in self.alerts:
            if alert.id == alert_id:
                alert.status = AlertStatus.RESOLVED
                alert.resolved_at = time.time()
                return alert
        return None
    
    def on_alert(self, callback: Callable):
        """注册告警回调"""
        self.callbacks.append(callback)
    
    def get_dashboard_data(self) -> Dict:
        """获取仪表盘数据"""
        snapshot = self.get_current_snapshot()
        active_alerts = self.get_active_alerts()
        
        # 计算趋势
        hourly_cost = self.get_hourly_cost()
        daily_cost = self.get_daily_cost()
        
        # 预测日消费
        hours_passed = datetime.now().hour + datetime.now().minute / 60
        if hours_passed > 0:
            projected_daily = daily_cost / hours_passed * 24
        else:
            projected_daily = daily_cost
        
        return {
            "snapshot": {
                "timestamp": snapshot.timestamp,
                "total_tokens": snapshot.total_tokens,
                "total_cost": snapshot.total_cost,
                "request_count": snapshot.request_count,
                "error_count": snapshot.error_count,
                "error_rate": round(snapshot.error_count / max(snapshot.request_count, 1) * 100, 1),
                "avg_latency_ms": snapshot.avg_latency_ms,
                "top_models": snapshot.top_models,
                "top_tasks": snapshot.top_tasks
            },
            "trends": {
                "hourly_cost": round(hourly_cost, 2),
                "daily_cost": round(daily_cost, 2),
                "projected_daily": round(projected_daily, 2)
            },
            "alerts": {
                "active_count": len(active_alerts),
                "active": [
                    {
                        "id": a.id,
                        "severity": a.severity.value,
                        "message": a.message,
                        "timestamp": a.timestamp,
                        "time_ago": self._format_time_ago(time.time() - a.timestamp)
                    }
                    for a in active_alerts[:10]
                ]
            }
        }
    
    def _format_time_ago(self, seconds: float) -> str:
        """格式化时间"""
        if seconds < 60:
            return f"{int(seconds)}秒前"
        elif seconds < 3600:
            return f"{int(seconds/60)}分钟前"
        else:
            return f"{int(seconds/3600)}小时前"


def get_monitor(config_path: str = "config.json") -> TokenMonitor:
    """获取监控实例"""
    return TokenMonitor(config_path)
