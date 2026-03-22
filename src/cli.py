"""
GCC Meeting Assistant - 命令行界面

Author: maxbay
Email: xcbai25@stu.pku.edu.cn
"""
import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path

from config import config
from llm_engine import LLMEngine, process_meeting
from database import Database
from models import TaskStatus


def print_banner():
    """打印欢迎信息"""
    print("""
╔══════════════════════════════════════════════════════════╗
║           📝 GCC Meeting Assistant                       ║
║              智能会议纪要生成器                           ║
╚══════════════════════════════════════════════════════════╝
""")


def cmd_process(args):
    """处理会议内容"""
    print("🔄 正在处理会议内容...")
    
    # 读取内容
    if args.file:
        with open(args.file, 'r', encoding='utf-8') as f:
            content = f.read()
    else:
        print("请输入会议内容（输入空行结束）：")
        lines = []
        while True:
            line = input()
            if not line.strip():
                break
            lines.append(line)
        content = '\n'.join(lines)
    
    if not content.strip():
        print("❌ 会议内容为空")
        return
    
    # 处理
    engine = LLMEngine(provider=args.provider)
    meeting = engine.process_meeting(
        content=content,
        title=args.title,
        participants=args.participants.split(',') if args.participants else []
    )
    
    # 保存到数据库
    db = Database()
    db.save_meeting(meeting)
    
    # 输出
    print("\n" + "="*50)
    print(meeting.to_markdown())
    print("="*50)
    
    print(f"\n✅ 会议已保存，ID: {meeting.id}")
    print(f"📊 提取到 {len(meeting.action_items)} 个行动项")
    
    # 保存到文件
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(meeting.to_markdown())
        print(f"💾 已保存到: {args.output}")


def cmd_list(args):
    """列出会议记录"""
    db = Database()
    meetings = db.get_all_meetings(limit=args.limit)
    
    if not meetings:
        print("📭 暂无会议记录")
        return
    
    print(f"\n📋 最近 {len(meetings)} 条会议记录:\n")
    print(f"{'ID':<20} {'日期':<20} {'标题':<30} {'任务数':<10}")
    print("-" * 80)
    
    for m in meetings:
        date_str = datetime.fromisoformat(m.date).strftime('%Y-%m-%d %H:%M')
        title = (m.title or '未命名')[:28]
        print(f"{m.id:<20} {date_str:<20} {title:<30} {len(m.action_items):<10}")


def cmd_show(args):
    """显示会议详情"""
    db = Database()
    meeting = db.get_meeting(args.id)
    
    if not meeting:
        print(f"❌ 未找到会议: {args.id}")
        return
    
    print(meeting.to_markdown())


def cmd_tasks(args):
    """列出任务"""
    db = Database()
    
    if args.status == 'pending':
        tasks = db.get_pending_tasks()
        title = "待处理任务"
    elif args.status == 'overdue':
        tasks = db.get_overdue_tasks()
        title = "⚠️ 逾期任务"
    else:
        # 获取所有任务
        meetings = db.get_all_meetings()
        tasks = []
        for m in meetings:
            tasks.extend(m.action_items)
        title = "所有任务"
    
    if not tasks:
        print(f"📭 暂无{title}")
        return
    
    print(f"\n{title} ({len(tasks)}):\n")
    print(f"{'任务':<40} {'负责人':<15} {'截止日期':<15} {'状态':<10}")
    print("-" * 80)
    
    for task in tasks:
        desc = task.description[:38] + '..' if len(task.description) > 40 else task.description
        owner = task.owner or '未分配'
        deadline = task.deadline or '未设定'
        status = task.status.value
        print(f"{desc:<40} {owner:<15} {deadline:<15} {status:<10}")


def cmd_complete(args):
    """标记任务完成"""
    db = Database()
    db.update_task_status(
        args.task_id,
        TaskStatus.COMPLETED,
        datetime.now().isoformat()
    )
    print(f"✅ 任务已标记为完成: {args.task_id}")


def cmd_report(args):
    """生成报告（日报或周报）"""
    db = Database()
    
    if args.type == 'daily':
        # 生成日报
        from reminder import ReminderSystem
        reminder = ReminderSystem()
        reminder.db = db
        report_content = reminder.get_daily_report()
        report_type = "日报"
    else:
        # 生成周报
        today = datetime.now()
        week_start = today - timedelta(days=today.weekday())
        report = db.get_weekly_report_data(week_start)
        report_content = report.to_markdown()
        report_type = "周报"
    
    print(report_content)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(report_content)
        print(f"\n💾 {report_type}已保存到: {args.output}")


def cmd_search(args):
    """搜索会议"""
    db = Database()
    meetings = db.search_meetings(args.keyword)
    
    if not meetings:
        print(f"🔍 未找到包含 '{args.keyword}' 的会议")
        return
    
    print(f"\n🔍 找到 {len(meetings)} 条相关记录:\n")
    for m in meetings:
        date_str = datetime.fromisoformat(m.date).strftime('%Y-%m-%d')
        print(f"[{date_str}] {m.title or '未命名'} ({m.id})")


def cmd_delete(args):
    """删除会议"""
    db = Database()
    db.delete_meeting(args.id)
    print(f"🗑️ 已删除会议: {args.id}")


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description='GCC Meeting Assistant - 智能会议纪要生成器',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 处理会议文件
  python cli.py process -f meeting.txt -t "周会" -o output.md
  
  # 交互式输入
  python cli.py process -t "项目讨论会"
  
  # 列出所有会议
  python cli.py list
  
  # 查看会议详情
  python cli.py show mtg_20240321103045
  
  # 查看待处理任务
  python cli.py tasks --status pending
  
  # 生成周报
  python cli.py report -o weekly.md
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # process 命令
    process_parser = subparsers.add_parser('process', help='处理会议内容')
    process_parser.add_argument('-f', '--file', help='会议内容文件路径')
    process_parser.add_argument('-t', '--title', default='', help='会议标题')
    process_parser.add_argument('-p', '--participants', help='参会人员（逗号分隔）')
    process_parser.add_argument('-o', '--output', help='输出文件路径')
    process_parser.add_argument('--provider', default='rule_based', 
                                choices=['rule_based', 'openai', 'anthropic'],
                                help='LLM 提供商')
    
    # list 命令
    list_parser = subparsers.add_parser('list', help='列出会议记录')
    list_parser.add_argument('-n', '--limit', type=int, default=20, help='显示数量')
    
    # show 命令
    show_parser = subparsers.add_parser('show', help='显示会议详情')
    show_parser.add_argument('id', help='会议ID')
    
    # tasks 命令
    tasks_parser = subparsers.add_parser('tasks', help='列出任务')
    tasks_parser.add_argument('--status', choices=['all', 'pending', 'overdue'],
                              default='pending', help='任务状态筛选')
    
    # complete 命令
    complete_parser = subparsers.add_parser('complete', help='标记任务完成')
    complete_parser.add_argument('task_id', help='任务ID')
    
    # report 命令
    report_parser = subparsers.add_parser('report', help='生成周报或日报')
    report_parser.add_argument('-o', '--output', help='输出文件路径')
    report_parser.add_argument('-t', '--type', choices=['daily', 'weekly'], 
                               default='weekly', help='报告类型 (daily/weekly)')
    
    # search 命令
    search_parser = subparsers.add_parser('search', help='搜索会议')
    search_parser.add_argument('keyword', help='搜索关键词')
    
    # delete 命令
    delete_parser = subparsers.add_parser('delete', help='删除会议')
    delete_parser.add_argument('id', help='会议ID')
    
    args = parser.parse_args()
    
    if not args.command:
        print_banner()
        parser.print_help()
        return
    
    # 执行命令
    commands = {
        'process': cmd_process,
        'list': cmd_list,
        'show': cmd_show,
        'tasks': cmd_tasks,
        'complete': cmd_complete,
        'report': cmd_report,
        'search': cmd_search,
        'delete': cmd_delete,
    }
    
    if args.command in commands:
        commands[args.command](args)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
