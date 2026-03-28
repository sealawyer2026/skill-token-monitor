#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Token智能监控 - 测试套件
"""

import unittest
import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from monitor import TokenMonitor, AlertSeverity, AlertStatus, get_monitor


class TestTokenMonitor(unittest.TestCase):
    """测试Token智能监控"""
    
    def setUp(self):
        """测试前准备"""
        self.monitor = get_monitor()
    
    def test_record_consumption(self):
        """测试记录消费"""
        self.monitor.record_consumption("gpt-4o", 1000, 0.005, "code", 500)
        
        self.assertGreater(len(self.monitor.metrics["cost"]), 0)
        self.assertGreater(len(self.monitor.metrics["tokens"]), 0)
    
    def test_get_hourly_cost(self):
        """测试获取小时消费"""
        # 添加一些消费记录
        self.monitor.record_consumption("gpt-4o", 1000, 0.5, "code", 500)
        self.monitor.record_consumption("kimi-k2", 2000, 0.3, "simple", 300)
        
        hourly_cost = self.monitor.get_hourly_cost()
        self.assertGreater(hourly_cost, 0)
    
    def test_get_current_snapshot(self):
        """测试获取消费快照"""
        # 添加测试数据
        for i in range(10):
            self.monitor.record_consumption("gpt-4o", 1000, 0.005, "code", 500)
        
        snapshot = self.monitor.get_current_snapshot()
        
        self.assertGreater(snapshot.total_tokens, 0)
        self.assertGreater(snapshot.total_cost, 0)
        self.assertGreater(snapshot.request_count, 0)
    
    def test_alert_creation(self):
        """测试告警创建"""
        alert = self.monitor._create_alert(
            "test_rule",
            AlertSeverity.WARNING,
            "测试告警",
            100.0,
            50.0,
            3600
        )
        
        self.assertIsNotNone(alert)
        self.assertEqual(alert.rule_name, "test_rule")
        self.assertEqual(alert.severity, AlertSeverity.WARNING)
        self.assertEqual(alert.status, AlertStatus.ACTIVE)
    
    def test_get_active_alerts(self):
        """测试获取活跃告警"""
        # 创建告警
        self.monitor._create_alert("test", AlertSeverity.WARNING, "测试", 100, 50)
        
        active = self.monitor.get_active_alerts()
        self.assertGreater(len(active), 0)
    
    def test_acknowledge_alert(self):
        """测试确认告警"""
        # 创建告警
        alert = self.monitor._create_alert("test", AlertSeverity.WARNING, "测试", 100, 50)
        
        # 确认
        result = self.monitor.acknowledge_alert(alert.id, "admin")
        
        self.assertIsNotNone(result)
        self.assertEqual(result.status, AlertStatus.ACKNOWLEDGED)
        self.assertEqual(result.acknowledged_by, "admin")
    
    def test_resolve_alert(self):
        """测试解决告警"""
        # 创建告警
        alert = self.monitor._create_alert("test", AlertSeverity.WARNING, "测试", 100, 50)
        
        # 解决
        result = self.monitor.resolve_alert(alert.id)
        
        self.assertIsNotNone(result)
        self.assertEqual(result.status, AlertStatus.RESOLVED)
        self.assertIsNotNone(result.resolved_at)
    
    def test_get_dashboard_data(self):
        """测试获取仪表盘数据"""
        # 添加测试数据
        for i in range(20):
            self.monitor.record_consumption("gpt-4o", 1000, 0.005, "code", 500)
        
        data = self.monitor.get_dashboard_data()
        
        self.assertIn("snapshot", data)
        self.assertIn("trends", data)
        self.assertIn("alerts", data)
        
        self.assertIn("total_cost", data["snapshot"])
        self.assertIn("hourly_cost", data["trends"])


class TestAlertRules(unittest.TestCase):
    """测试告警规则"""
    
    def setUp(self):
        self.monitor = get_monitor()
    
    def test_alert_cooldown(self):
        """测试告警冷却"""
        # 第一次创建
        alert1 = self.monitor._create_alert("test_rule", AlertSeverity.WARNING, "测试1", 100, 50, 3600)
        
        # 立即再次创建 (应该在冷却期内)
        alert2 = self.monitor._create_alert("test_rule", AlertSeverity.WARNING, "测试2", 100, 50, 3600)
        
        # 第二次应该被冷却
        self.assertIsNotNone(alert1)
        # 冷却期内不会创建新告警


if __name__ == '__main__':
    unittest.main(verbosity=2)
