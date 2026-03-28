---
name: token-monitor
description: Token Monitor - 7x24 real-time monitoring center for AI token consumption with dashboards, alerts, and trend analysis.
---

# Token智能监控

7×24小时Token消费实时监控中心

## 功能

- ✅ 实时消费监控
- ✅ 异常自动告警
- ✅ 可视化仪表盘
- ✅ Top模型/任务统计
- ✅ 消费趋势预测

## 使用

```bash
# 启动实时监控仪表盘
python main.py dashboard --sample

# 查看消费快照
python main.py snapshot --sample

# 查看告警
python main.py alerts --sample

# 测试告警系统
python main.py test
```

## 告警规则

| 规则 | 条件 | 级别 |
|------|------|------|
| 小时限额 | 消费>¥10 | warning |
| 日限额 | 消费>¥100 | critical |
| 消费突增 | 增长>200% | warning |
| 错误率 | 错误>10% | critical |

## 仪表盘

实时显示：
- 小时/日消费
- Token消耗
- 请求数/错误率
- 平均延迟
- Top模型排行
- 活跃告警
