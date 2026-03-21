"""
GCC Meeting Assistant - 数据模型

Author: maxbay
Email: xcbai25@stu.pku.edu.cn
"""
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from enum import Enum
import json


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"      # 待处理
    IN_PROGRESS = "in_progress"  # 进行中
    COMPLETED = "completed"  # 已完成
    OVERDUE = "overdue"      # 已逾期


class Priority(Enum):
    """优先级"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class ActionItem:
    """行动项（任务）"""
    id: str = field(default_factory=lambda: f"task_{datetime.now().strftime('%Y%m%d%H%M%S')}")
    description: str = ""                    # 任务描述
    owner: str = ""                          # 负责人
    deadline: Optional[str] = None           # 截止日期
    status: TaskStatus = TaskStatus.PENDING  # 状态
    priority: Priority = Priority.MEDIUM     # 优先级
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: Optional[str] = None       # 完成时间
    github_issue_url: Optional[str] = None   # 关联的 GitHub Issue
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        data = asdict(self)
        data['status'] = self.status.value
        data['priority'] = self.priority.value
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ActionItem":
        """从字典创建"""
        data['status'] = TaskStatus(data.get('status', 'pending'))
        data['priority'] = Priority(data.get('priority', 'medium'))
        return cls(**data)
    
    def is_overdue(self) -> bool:
        """检查是否逾期"""
        if not self.deadline or self.status == TaskStatus.COMPLETED:
            return False
        try:
            deadline = datetime.fromisoformat(self.deadline)
            return datetime.now() > deadline
        except:
            return False
    
    def days_until_deadline(self) -> Optional[int]:
        """距离截止日期还有多少天"""
        if not self.deadline:
            return None
        try:
            deadline = datetime.fromisoformat(self.deadline)
            delta = deadline - datetime.now()
            return delta.days
        except:
            return None


@dataclass
class Meeting:
    """会议记录"""
    id: str = field(default_factory=lambda: f"mtg_{datetime.now().strftime('%Y%m%d%H%M%S')}")
    title: str = ""                          # 会议标题
    date: str = field(default_factory=lambda: datetime.now().isoformat())
    participants: List[str] = field(default_factory=list)  # 参会人员
    raw_content: str = ""                    # 原始会议内容
    
    # 提取的信息
    summary: str = ""                        # 会议摘要
    key_decisions: List[str] = field(default_factory=list)  # 关键决策
    action_items: List[ActionItem] = field(default_factory=list)  # 行动项
    next_meeting: Optional[str] = None       # 下次会议时间
    notes: List[str] = field(default_factory=list)  # 其他备注
    
    # 元数据
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    processed: bool = False                  # 是否已处理
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        data = asdict(self)
        data['action_items'] = [item.to_dict() for item in self.action_items]
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Meeting":
        """从字典创建"""
        if 'action_items' in data:
            data['action_items'] = [ActionItem.from_dict(item) for item in data['action_items']]
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
    
    def to_markdown(self) -> str:
        """生成 Markdown 格式会议纪要"""
        date_str = datetime.fromisoformat(self.date).strftime('%Y-%m-%d %H:%M')
        
        md = f"""# 会议纪要 - {self.title or '未命名会议'}

## 基本信息
- **日期**: {date_str}
- **参会人员**: {', '.join(self.participants) if self.participants else '未记录'}

## 会议摘要
{self.summary or '（待生成）'}

## 关键决策
"""
        if self.key_decisions:
            for i, decision in enumerate(self.key_decisions, 1):
                md += f"{i}. {decision}\n"
        else:
            md += "（无）\n"
        
        md += "\n## 行动项\n"
        if self.action_items:
            md += "| 任务 | 负责人 | 截止日期 | 状态 |\n"
            md += "|------|--------|----------|------|\n"
            for item in self.action_items:
                status_emoji = {
                    TaskStatus.PENDING: "⏳",
                    TaskStatus.IN_PROGRESS: "🔄",
                    TaskStatus.COMPLETED: "✅",
                    TaskStatus.OVERDUE: "⚠️"
                }.get(item.status, "⏳")
                deadline = item.deadline or "未设定"
                md += f"| {item.description[:50]}{'...' if len(item.description) > 50 else ''} | {item.owner or '待定'} | {deadline} | {status_emoji} |\n"
        else:
            md += "（无）\n"
        
        if self.next_meeting:
            md += f"\n## 下次会议\n{self.next_meeting}\n"
        
        if self.notes:
            md += "\n## 备注\n"
            for note in self.notes:
                md += f"- {note}\n"
        
        md += f"\n---\n*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*"
        
        return md
    
    def get_pending_tasks(self) -> List[ActionItem]:
        """获取待处理任务"""
        return [item for item in self.action_items 
                if item.status in [TaskStatus.PENDING, TaskStatus.IN_PROGRESS]]
    
    def get_overdue_tasks(self) -> List[ActionItem]:
        """获取逾期任务"""
        return [item for item in self.action_items if item.is_overdue()]


@dataclass
class WeeklyReport:
    """周报"""
    week_start: str
    week_end: str
    completed_tasks: List[ActionItem] = field(default_factory=list)
    pending_tasks: List[ActionItem] = field(default_factory=list)
    overdue_tasks: List[ActionItem] = field(default_factory=list)
    new_meetings: List[Meeting] = field(default_factory=list)
    summary: str = ""
    
    def to_markdown(self) -> str:
        """生成 Markdown 周报"""
        md = f"""# 周报 ({self.week_start} ~ {self.week_end})

## 本周完成
"""
        if self.completed_tasks:
            for task in self.completed_tasks:
                md += f"- ✅ {task.description} ({task.owner})\n"
        else:
            md += "（无）\n"
        
        md += "\n## 进行中\n"
        if self.pending_tasks:
            for task in self.pending_tasks:
                days_left = task.days_until_deadline()
                deadline_info = f" 剩余{days_left}天" if days_left is not None else ""
                md += f"- 🔄 {task.description} ({task.owner}){deadline_info}\n"
        else:
            md += "（无）\n"
        
        md += "\n## 已逾期\n"
        if self.overdue_tasks:
            for task in self.overdue_tasks:
                md += f"- ⚠️ {task.description} ({task.owner})\n"
        else:
            md += "（无）\n"
        
        md += f"\n## 本周会议\n"
        if self.new_meetings:
            for meeting in self.new_meetings:
                date_str = datetime.fromisoformat(meeting.date).strftime('%m-%d')
                md += f"- {date_str} {meeting.title or '未命名会议'}\n"
        else:
            md += "（无）\n"
        
        if self.summary:
            md += f"\n## 总结\n{self.summary}\n"
        
        return md
