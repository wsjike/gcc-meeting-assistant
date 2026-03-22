"""
GCC Meeting Assistant - 提醒系统

Author: maxbay
Email: xcbai25@stu.pku.edu.cn
"""
import time
import threading
from datetime import datetime, timedelta
from typing import List, Callable, Optional

from database import Database
from models import ActionItem, TaskStatus


class ReminderSystem:
    """任务提醒系统"""
    
    def __init__(self, check_interval: int = 3600):
        """
        初始化提醒系统
        
        Args:
            check_interval: 检查间隔（秒），默认1小时
        """
        self.check_interval = check_interval
        self.db = Database()
        self.callbacks: List[Callable] = []
        self.running = False
        self.thread: Optional[threading.Thread] = None
    
    def register_callback(self, callback: Callable):
        """
        注册提醒回调函数
        
        Args:
            callback: 回调函数，接收任务列表作为参数
        """
        self.callbacks.append(callback)
    
    def start(self):
        """启动提醒系统"""
        if self.running:
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        print(f"[提醒系统] 已启动，检查间隔: {self.check_interval}秒")
    
    def stop(self):
        """停止提醒系统"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        print("[提醒系统] 已停止")
    
    def _run(self):
        """运行循环"""
        while self.running:
            try:
                self._check_reminders()
            except Exception as e:
                print(f"[提醒系统] 检查出错: {e}")
            
            # 等待下一次检查
            for _ in range(self.check_interval):
                if not self.running:
                    break
                time.sleep(1)
    
    def _check_reminders(self):
        """检查需要提醒的任务"""
        now = datetime.now()
        
        # 获取待处理任务
        pending_tasks = self.db.get_pending_tasks()
        
        reminders = {
            "due_soon": [],      # 即将到期（24小时内）
            "overdue": [],       # 已逾期
            "daily_summary": []  # 今日任务
        }
        
        for task in pending_tasks:
            if not task.deadline:
                continue
            
            try:
                deadline = datetime.fromisoformat(task.deadline)
                time_until = deadline - now
                
                # 已逾期
                if time_until.total_seconds() < 0:
                    reminders["overdue"].append(task)
                
                # 24小时内到期
                elif time_until.total_seconds() < 24 * 3600:
                    reminders["due_soon"].append(task)
                
                # 今日任务（截止日期是今天）
                if deadline.date() == now.date():
                    reminders["daily_summary"].append(task)
            
            except:
                continue
        
        # 触发回调
        if any(reminders.values()):
            for callback in self.callbacks:
                try:
                    callback(reminders)
                except Exception as e:
                    print(f"[提醒系统] 回调执行失败: {e}")
    
    def check_now(self) -> dict:
        """
        立即检查一次
        
        Returns:
            提醒信息字典
        """
        now = datetime.now()
        pending_tasks = self.db.get_pending_tasks()
        overdue_tasks = self.db.get_overdue_tasks()
        
        reminders = {
            "due_soon": [],
            "overdue": overdue_tasks,
            "today": [],
            "this_week": []
        }
        
        for task in pending_tasks:
            if not task.deadline:
                continue
            
            try:
                deadline = datetime.fromisoformat(task.deadline)
                time_until = deadline - now
                
                if time_until.total_seconds() < 24 * 3600:
                    reminders["due_soon"].append(task)
                
                if deadline.date() == now.date():
                    reminders["today"].append(task)
                elif deadline.date() <= now.date() + timedelta(days=7):
                    reminders["this_week"].append(task)
            
            except:
                continue
        
        return reminders
    
    def get_daily_report(self) -> str:
        """生成每日报告"""
        reminders = self.check_now()
        
        report = f"""# 📅 每日任务报告 ({datetime.now().strftime('%Y-%m-%d')})

## ⏰ 今日任务 ({len(reminders['today'])})
"""
        if reminders["today"]:
            for task in reminders["today"]:
                report += f"- {task.description} ({task.owner or '未分配'})\n"
        else:
            report += "（无）\n"
        
        report += f"\n## 🔔 即将到期 ({len(reminders['due_soon'])})\n"
        if reminders["due_soon"]:
            for task in reminders["due_soon"]:
                days = task.days_until_deadline()
                time_info = f"剩余{days}天" if days is not None else "即将到期"
                report += f"- {task.description} ({task.owner or '未分配'}) - {time_info}\n"
        else:
            report += "（无）\n"
        
        report += f"\n## ⚠️ 已逾期 ({len(reminders['overdue'])})\n"
        if reminders["overdue"]:
            for task in reminders["overdue"]:
                report += f"- {task.description} ({task.owner or '未分配'})\n"
        else:
            report += "（无）\n"
        
        report += f"\n## 📊 本周任务 ({len(reminders['this_week'])})\n"
        if reminders["this_week"]:
            for task in reminders["this_week"]:
                report += f"- {task.description} ({task.owner or '未分配'})\n"
        else:
            report += "（无）\n"
        
        return report


class NotificationManager:
    """通知管理器 - 支持多种通知渠道"""
    
    def __init__(self):
        self.channels = {}
    
    def register_channel(self, name: str, sender: Callable):
        """
        注册通知渠道
        
        Args:
            name: 渠道名称
            sender: 发送函数
        """
        self.channels[name] = sender
    
    def send(self, message: str, channels: List[str] = None):
        """
        发送通知
        
        Args:
            message: 消息内容
            channels: 指定渠道，None 表示所有渠道
        """
        target_channels = channels or list(self.channels.keys())
        
        for channel_name in target_channels:
            if channel_name in self.channels:
                try:
                    self.channels[channel_name](message)
                except Exception as e:
                    print(f"[通知] {channel_name} 发送失败: {e}")
    
    def send_reminder(self, reminders: dict):
        """
        发送提醒通知
        
        Args:
            reminders: 提醒信息字典
        """
        messages = []
        
        if reminders.get("overdue"):
            messages.append(f"⚠️ 有 {len(reminders['overdue'])} 个任务已逾期！")
        
        if reminders.get("due_soon"):
            messages.append(f"⏰ 有 {len(reminders['due_soon'])} 个任务即将到期（24小时内）")
        
        if messages:
            self.send("\n".join(messages))


# 便捷函数
def setup_reminders(db: Database = None) -> ReminderSystem:
    """
    快速设置提醒系统
    
    示例:
        reminder = setup_reminders()
        
        def on_remind(reminders):
            print(f"逾期任务: {len(reminders['overdue'])}")
        
        reminder.register_callback(on_remind)
        reminder.start()
    """
    return ReminderSystem()


def print_reminder(reminders: dict):
    """打印提醒信息到控制台"""
    print("\n" + "="*50)
    print("📢 任务提醒")
    print("="*50)
    
    if reminders.get("overdue"):
        print(f"\n⚠️ 逾期任务 ({len(reminders['overdue'])}):")
        for task in reminders["overdue"]:
            print(f"  - {task.description[:50]} ({task.owner or '未分配'})")
    
    if reminders.get("due_soon"):
        print(f"\n⏰ 即将到期 ({len(reminders['due_soon'])}):")
        for task in reminders["due_soon"]:
            print(f"  - {task.description[:50]} ({task.owner or '未分配'})")
    
    print("="*50 + "\n")
