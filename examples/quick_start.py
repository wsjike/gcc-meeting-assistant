"""
GCC Meeting Assistant - 快速开始示例

Author: maxbay
Email: xcbai25@stu.pku.edu.cn
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from llm_engine import process_meeting
from database import Database


def demo_1_basic_usage():
    """示例1: 基础使用"""
    print("=" * 60)
    print("示例1: 基础使用 - 处理会议内容")
    print("=" * 60)
    
    meeting_content = """
今天讨论了 Q2 的产品路线图。

主要决策：
- 决定优先开发移动端应用
- 推迟桌面版的发布到 Q3

任务分配：
- 张三负责完成 UI 设计稿，下周三前提交
- 李四负责技术调研，本周五前完成
- 王五联系设计团队确认视觉风格

下次会议定在下周二上午10点。
"""
    
    # 处理会议（使用 rule_based 模式，无需 API）
    meeting = process_meeting(
        content=meeting_content,
        title="Q2 产品路线图讨论",
        provider="rule_based"
    )
    
    print("\n生成的会议纪要：")
    print("-" * 60)
    print(meeting.to_markdown())
    print("-" * 60)
    
    print(f"\n✅ 提取到 {len(meeting.action_items)} 个行动项")
    print(f"✅ 识别到 {len(meeting.key_decisions)} 个关键决策")


def demo_2_save_and_retrieve():
    """示例2: 保存和查询"""
    print("\n" + "=" * 60)
    print("示例2: 保存到数据库并查询")
    print("=" * 60)
    
    # 创建数据库
    db = Database()
    
    # 处理会议
    meeting = process_meeting(
        content="讨论了新功能开发。Alice 负责后端 API，Bob 负责前端页面。",
        title="功能开发会议"
    )
    
    # 保存
    meeting_id = db.save_meeting(meeting)
    print(f"\n✅ 会议已保存，ID: {meeting_id}")
    
    # 查询
    retrieved = db.get_meeting(meeting_id)
    print(f"✅ 查询成功: {retrieved.title}")
    print(f"   任务数: {len(retrieved.action_items)}")


def demo_3_task_management():
    """示例3: 任务管理"""
    print("\n" + "=" * 60)
    print("示例3: 任务管理")
    print("=" * 60)
    
    db = Database()
    
    # 获取待处理任务
    pending = db.get_pending_tasks()
    print(f"\n📋 待处理任务: {len(pending)}")
    
    for task in pending[:3]:  # 显示前3个
        print(f"  - {task.description[:40]}... ({task.owner or '未分配'})")
    
    # 获取逾期任务
    overdue = db.get_overdue_tasks()
    print(f"\n⚠️ 逾期任务: {len(overdue)}")


def demo_4_weekly_report():
    """示例4: 生成周报"""
    print("\n" + "=" * 60)
    print("示例4: 生成周报")
    print("=" * 60)
    
    from datetime import datetime
    
    db = Database()
    
    # 获取本周数据
    today = datetime.now()
    report = db.get_weekly_report_data(today)
    
    print("\n周报预览：")
    print("-" * 60)
    print(report.to_markdown()[:800] + "...")
    print("-" * 60)


def demo_5_batch_process():
    """示例5: 批量处理会议文件"""
    print("\n" + "=" * 60)
    print("示例5: 批量处理会议文件")
    print("=" * 60)
    
    # 读取示例文件
    demo_file = os.path.join(os.path.dirname(__file__), 'demo_meeting.txt')
    
    if os.path.exists(demo_file):
        with open(demo_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        meeting = process_meeting(content, "GCC 技术组周会")
        
        print(f"\n✅ 处理完成: {meeting.title}")
        print(f"   参会人员: {', '.join(meeting.participants) if meeting.participants else '未提取'}")
        print(f"   关键决策: {len(meeting.key_decisions)}")
        print(f"   行动项: {len(meeting.action_items)}")
        
        # 保存到数据库
        db = Database()
        db.save_meeting(meeting)
        print(f"   已保存到数据库")
        
        # 显示行动项
        print("\n📋 提取的行动项：")
        for i, item in enumerate(meeting.action_items, 1):
            print(f"  {i}. {item.description[:50]}")
            print(f"     负责人: {item.owner or '未分配'} | 截止: {item.deadline or '未设定'}")
    else:
        print(f"❌ 示例文件不存在: {demo_file}")


if __name__ == '__main__':
    print("📝 GCC Meeting Assistant - 快速开始")
    print()
    
    demo_1_basic_usage()
    demo_2_save_and_retrieve()
    demo_3_task_management()
    demo_4_weekly_report()
    demo_5_batch_process()
    
    print("\n" + "=" * 60)
    print("所有示例执行完成！")
    print("=" * 60)
    print("\n💡 提示：")
    print("   - 使用 'python src/cli.py --help' 查看命令行工具")
    print("   - 使用 'python src/cli.py process -f examples/demo_meeting.txt' 处理文件")
    print("   - 数据保存在 data/meetings.db")
