#!/usr/bin/env python3
"""
GCC Meeting Assistant - 演示脚本
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
from index import quick_process, quick_tasks
import json

# 示例会议内容 - 使用更清晰的格式
meeting_content = """
会议：产品迭代规划会
参会：Alice, Bob, Charlie
时间：2024-03-20

会议议程：

1. 上周回顾
   - Alice完成了用户调研报告
   - Bob修复了3个关键bug

2. 本周任务分配
   【任务1】完成登录页面UI设计
   负责人：Alice
   截止日期：2024-03-25
   优先级：高
   
   【任务2】优化数据库查询性能
   负责人：Bob
   截止日期：2024-03-28
   优先级：中
   
   【任务3】编写API文档
   负责人：Charlie
   截止日期：2024-03-26
   优先级：低

3. 关键决策
   - 确定使用React作为前端框架
   - 数据库迁移到PostgreSQL
   - 下周五进行代码评审

4. 下次会议
   时间：2024-03-27 14:00
   议题：进度同步和技术分享
"""

print('='*60)
print('📋 会议处理结果')
print('='*60)
print()

result = quick_process(meeting_content, title='产品迭代规划会')

print('🆔 Meeting ID:', result['meeting_id'])
print('📌 Title:', result['title'])
print()
print('-'*60)
print('📝 会议摘要:')
print('-'*60)
print(result['summary'])
print()
print('-'*60)
print('🔑 关键决策:')
print('-'*60)
for i, decision in enumerate(result['key_decisions'], 1):
    print(f"{i}. {decision}")
print()
print('-'*60)
print('✅ 行动项:')
print('-'*60)
for item in result['action_items']:
    print(f"  • {item['description']}")
    print(f"    负责人: {item['owner'] or '待定'} | 截止: {item['deadline'] or '未设定'} | 优先级: {item['priority']}")
    print()
print('-'*60)
print('📅 下次会议:', result['next_meeting'] or '未设定')
print()
print('='*60)
print('📄 完整Markdown纪要:')
print('='*60)
print(result['markdown'])
print()
print('='*60)
print('📊 任务统计')
print('='*60)
tasks = quick_tasks('all')
print(f"总任务数: {tasks['total']}")
for task in tasks['tasks'][:5]:
    status_emoji = {'pending': '⏳', 'completed': '✅', 'overdue': '⚠️'}.get(task['status'], '⏳')
    print(f"  {status_emoji} {task['description'][:40]}... ({task['owner']})")
