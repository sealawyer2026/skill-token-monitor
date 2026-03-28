#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Token智能监控 - CLI入口
Token Monitor CLI

7×24小时Token消费监控中心
"""

import argparse
import json
import sys
import time
import threading
from datetime import datetime

from monitor import TokenMonitor, AlertSeverity, get_monitor


def print_header():
    """打印标题"""
    print("""
╔══════════════════════════════════════════════╗
║     Token智能监控 v1.0.0                     ║
║     7×24小时实时监控中心                     ║
╚══════════════════════════════════════════════╝
""")


def generate_sample_data(monitor: TokenMonitor, count: int = 100):
    """生成示例数据"""
    import random
    
    models = ["gpt-4o", "gpt-4o-mini", "kimi-k2", "doubao-pro"]
    tasks = ["code", "simple", "long_context"]
    
    for i in range(count):
        model = random.choice(models)
        task = random.choice(tasks)
        tokens = random.randint(100, 2000)
        
        # 成本计算
        cost_per_1k = {"gpt-4o": 0.005, "gpt-4o-mini": 0.00015, "kimi-k2": 0.00015, "doubao-pro": 0.00008}[model]
        cost = tokens / 1000 * cost_per_1k
        
        # 模拟一些高消费
        if i % 20 == 0:
            cost *= 5
        
        latency = random.randint(200, 1500)
        error = random.random() < 0.05  # 5%错误率
        
        monitor.record_consumption(model, tokens, cost, task, latency, error)
    
    print(f"✅ 已生成 {count} 条模拟数据")


def cmd_dashboard(args):
    """显示仪表盘"""
    monitor = get_monitor(args.config)
    
    # 生成示例数据
    if args.sample:
        generate_sample_data(monitor, 200)
    
    if not args.no_monitor:
        monitor.start()
    
    try:
        while True:
            # 清屏
            print("\033[2J\033[H", end="")
            
            print_header()
            
            data = monitor.get_dashboard_data()
            snapshot = data["snapshot"]
            trends = data["trends"]
            alerts = data["alerts"]
            
            # 概览
            print("📊 实时监控")
            print("=" * 60)
            print(f"   🕐 更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print()
            
            # 关键指标
            print("💰 消费指标")
            print("-" * 60)
            print(f"   小时消费: ¥{trends['hourly_cost']:.2f}")
            print(f"   今日消费: ¥{trends['daily_cost']:.2f}")
            print(f"   预计日消费: ¥{trends['projected_daily']:.2f}")
            print(f"   Token消耗: {snapshot['total_tokens']:,}")
            print()
            
            # 请求指标
            print("📈 请求指标")
            print("-" * 60)
            print(f"   请求数: {snapshot['request_count']:,}")
            print(f"   错误数: {snapshot['error_count']}")
            print(f"   错误率: {snapshot['error_rate']}%")
            print(f"   平均延迟: {snapshot['avg_latency_ms']}ms")
            print()
            
            # Top模型
            print("🤖 Top模型 (按消费)")
            print("-" * 60)
            for m in snapshot['top_models'][:3]:
                print(f"   {m['model']:<20} ¥{m['cost']:.2f}")
            print()
            
            # 告警
            if alerts['active_count'] > 0:
                print(f"🚨 活跃告警 ({alerts['active_count']})")
                print("-" * 60)
                for a in alerts['active'][:3]:
                    icon = "🔴" if a['severity'] == 'critical' else "🟠" if a['severity'] == 'warning' else "🔵"
                    print(f"   {icon} {a['message']} ({a['time_ago']})")
                print()
            else:
                print("✅ 无活跃告警")
                print()
            
            print(f"按 Ctrl+C 退出 | 刷新间隔: {args.refresh}s")
            
            time.sleep(args.refresh)
    
    except KeyboardInterrupt:
        print("\n\n👋 再见！")
        monitor.stop()


def cmd_snapshot(args):
    """显示快照"""
    monitor = get_monitor(args.config)
    
    if args.sample:
        generate_sample_data(monitor, 100)
    
    snapshot = monitor.get_current_snapshot()
    
    print("📸 消费快照")
    print("=" * 60)
    print(f"   时间: {datetime.fromtimestamp(snapshot.timestamp).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"   Token消耗: {snapshot.total_tokens:,}")
    print(f"   消费金额: ¥{snapshot.total_cost:.2f}")
    print(f"   请求数: {snapshot.request_count}")
    print(f"   错误数: {snapshot.error_count}")
    print(f"   平均延迟: {snapshot.avg_latency_ms}ms")
    print()
    
    print("🤖 Top模型")
    print("-" * 60)
    for m in snapshot.top_models[:5]:
        print(f"   {m['model']:<20} ¥{m['cost']:.2f}")
    print()
    
    print("📋 Top任务")
    print("-" * 60)
    for t in snapshot.top_tasks[:5]:
        print(f"   {t['task']:<20} ¥{t['cost']:.2f}")


def cmd_alerts(args):
    """查看告警"""
    monitor = get_monitor(args.config)
    
    if args.sample:
        generate_sample_data(monitor, 200)
        # 触发一些告警
        for i in range(10):
            monitor.record_consumption("gpt-4o", 10000, 0.5, "code", 1000)
    
    alerts = monitor.get_alert_history(args.hours)
    active = monitor.get_active_alerts()
    
    print(f"🚨 告警列表 (最近{args.hours}小时)")
    print("=" * 80)
    
    if not alerts:
        print("   无告警记录")
        return
    
    print(f"   活跃告警: {len(active)} | 历史告警: {len(alerts)}")
    print()
    
    print(f"{'ID':<20} {'级别':<10} {'状态':<12} {'消息':<40}")
    print("-" * 80)
    
    for a in alerts[:20]:
        icon = "🔴" if a.severity == AlertSeverity.CRITICAL else "🟠" if a.severity == AlertSeverity.WARNING else "🔵"
        print(f"{a.id:<20} {icon} {a.severity.value:<8} {a.status.value:<12} {a.message:<40}")


def cmd_test(args):
    """测试告警"""
    monitor = get_monitor(args.config)
    
    print("🧪 测试告警系统")
    print()
    
    # 生成正常数据
    generate_sample_data(monitor, 50)
    print()
    
    # 模拟高消费
    print("🔥 模拟高消费场景...")
    for i in range(20):
        monitor.record_consumption("gpt-4o", 5000, 0.25, "code", 800)
    
    time.sleep(1)
    
    # 检查告警
    alerts = monitor.get_active_alerts()
    
    if alerts:
        print(f"✅ 成功触发 {len(alerts)} 个告警:")
        for a in alerts:
            print(f"   {a.severity.value}: {a.message}")
    else:
        print("⚠️ 未触发告警 (可能需要更多数据)")


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="Token智能监控 - 7×24小时实时监控中心",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 启动实时监控仪表盘
  python main.py dashboard --sample
  
  # 查看消费快照
  python main.py snapshot --sample
  
  # 查看告警历史
  python main.py alerts --sample --hours 24
  
  # 测试告警系统
  python main.py test

功能:
  - 实时消费监控
  - 异常自动告警
  - 可视化仪表盘
  - Top模型/任务统计

告警规则:
  - 小时消费超过阈值
  - 日消费超过阈值
  - 消费突增检测
  - 错误率过高
        """
    )
    
    parser.add_argument('--version', action='version', version='Token智能监控 v1.0.0')
    parser.add_argument('--config', default='config.json', help='配置文件路径')
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # dashboard 命令
    dashboard_parser = subparsers.add_parser('dashboard', help='启动仪表盘')
    dashboard_parser.add_argument('--refresh', type=int, default=5, help='刷新间隔(秒)')
    dashboard_parser.add_argument('--sample', action='store_true', help='使用示例数据')
    dashboard_parser.add_argument('--no-monitor', action='store_true', help='不启动后台监控')
    
    # snapshot 命令
    snapshot_parser = subparsers.add_parser('snapshot', help='查看快照')
    snapshot_parser.add_argument('--sample', action='store_true', help='使用示例数据')
    
    # alerts 命令
    alerts_parser = subparsers.add_parser('alerts', help='查看告警')
    alerts_parser.add_argument('--hours', type=int, default=24, help='小时数')
    alerts_parser.add_argument('--sample', action='store_true', help='使用示例数据')
    
    # test 命令
    test_parser = subparsers.add_parser('test', help='测试告警')
    
    args = parser.parse_args()
    
    if not args.command:
        print_header()
        parser.print_help()
        sys.exit(0)
    
    try:
        if args.command == 'dashboard':
            cmd_dashboard(args)
        elif args.command == 'snapshot':
            cmd_snapshot(args)
        elif args.command == 'alerts':
            cmd_alerts(args)
        elif args.command == 'test':
            cmd_test(args)
    except KeyboardInterrupt:
        print("\n\n操作已取消")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
