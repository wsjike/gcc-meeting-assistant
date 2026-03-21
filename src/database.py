"""
GCC Meeting Assistant - 数据库管理

Author: maxbay
Email: xcbai25@stu.pku.edu.cn
"""
import json
import sqlite3
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from pathlib import Path

from models import Meeting, ActionItem, TaskStatus, WeeklyReport


class Database:
    """SQLite 数据库管理"""
    
    def __init__(self, db_path: str = "data/meetings.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """初始化数据库表"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # 会议表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS meetings (
                    id TEXT PRIMARY KEY,
                    title TEXT,
                    date TEXT,
                    participants TEXT,
                    raw_content TEXT,
                    summary TEXT,
                    key_decisions TEXT,
                    next_meeting TEXT,
                    notes TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    processed INTEGER DEFAULT 0
                )
            ''')
            
            # 行动项表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS action_items (
                    id TEXT PRIMARY KEY,
                    meeting_id TEXT,
                    description TEXT,
                    owner TEXT,
                    deadline TEXT,
                    status TEXT DEFAULT 'pending',
                    priority TEXT DEFAULT 'medium',
                    created_at TEXT,
                    completed_at TEXT,
                    github_issue_url TEXT,
                    FOREIGN KEY (meeting_id) REFERENCES meetings (id)
                )
            ''')
            
            conn.commit()
    
    def save_meeting(self, meeting: Meeting) -> str:
        """保存会议记录"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO meetings 
                (id, title, date, participants, raw_content, summary, 
                 key_decisions, next_meeting, notes, created_at, updated_at, processed)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                meeting.id,
                meeting.title,
                meeting.date,
                json.dumps(meeting.participants),
                meeting.raw_content,
                meeting.summary,
                json.dumps(meeting.key_decisions),
                meeting.next_meeting,
                json.dumps(meeting.notes),
                meeting.created_at,
                datetime.now().isoformat(),
                int(meeting.processed)
            ))
            
            # 保存行动项
            for item in meeting.action_items:
                cursor.execute('''
                    INSERT OR REPLACE INTO action_items
                    (id, meeting_id, description, owner, deadline, status, 
                     priority, created_at, completed_at, github_issue_url)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    item.id,
                    meeting.id,
                    item.description,
                    item.owner,
                    item.deadline,
                    item.status.value,
                    item.priority.value,
                    item.created_at,
                    item.completed_at,
                    item.github_issue_url
                ))
            
            conn.commit()
        
        return meeting.id
    
    def get_meeting(self, meeting_id: str) -> Optional[Meeting]:
        """获取单个会议记录"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM meetings WHERE id = ?', (meeting_id,))
            row = cursor.fetchone()
            
            if not row:
                return None
            
            meeting = self._row_to_meeting(row)
            
            # 加载行动项
            cursor.execute('SELECT * FROM action_items WHERE meeting_id = ?', (meeting_id,))
            item_rows = cursor.fetchall()
            meeting.action_items = [self._row_to_action_item(r) for r in item_rows]
            
            return meeting
    
    def get_all_meetings(self, limit: int = 100) -> List[Meeting]:
        """获取所有会议记录"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute(
                'SELECT * FROM meetings ORDER BY date DESC LIMIT ?',
                (limit,)
            )
            rows = cursor.fetchall()
            
            meetings = []
            for row in rows:
                meeting = self._row_to_meeting(row)
                
                # 加载行动项
                cursor.execute(
                    'SELECT * FROM action_items WHERE meeting_id = ?',
                    (meeting.id,)
                )
                item_rows = cursor.fetchall()
                meeting.action_items = [self._row_to_action_item(r) for r in item_rows]
                
                meetings.append(meeting)
            
            return meetings
    
    def get_pending_tasks(self) -> List[ActionItem]:
        """获取所有待处理任务"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM action_items 
                WHERE status IN ('pending', 'in_progress')
                ORDER BY deadline ASC
            ''')
            
            return [self._row_to_action_item(row) for row in cursor.fetchall()]
    
    def get_overdue_tasks(self) -> List[ActionItem]:
        """获取所有逾期任务"""
        all_pending = self.get_pending_tasks()
        return [task for task in all_pending if task.is_overdue()]
    
    def update_task_status(self, task_id: str, status: TaskStatus, completed_at: str = None):
        """更新任务状态"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            if completed_at:
                cursor.execute('''
                    UPDATE action_items 
                    SET status = ?, completed_at = ?
                    WHERE id = ?
                ''', (status.value, completed_at, task_id))
            else:
                cursor.execute('''
                    UPDATE action_items 
                    SET status = ?
                    WHERE id = ?
                ''', (status.value, task_id))
            
            conn.commit()
    
    def update_task_github_url(self, task_id: str, github_url: str):
        """更新任务的 GitHub Issue URL"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE action_items 
                SET github_issue_url = ?
                WHERE id = ?
            ''', (github_url, task_id))
            conn.commit()
    
    def get_weekly_report_data(self, week_start: datetime) -> WeeklyReport:
        """获取周报数据"""
        week_end = week_start + timedelta(days=7)
        
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # 本周会议
            cursor.execute('''
                SELECT * FROM meetings 
                WHERE date >= ? AND date < ?
                ORDER BY date DESC
            ''', (week_start.isoformat(), week_end.isoformat()))
            
            meeting_rows = cursor.fetchall()
            meetings = []
            for row in meeting_rows:
                meeting = self._row_to_meeting(row)
                cursor.execute(
                    'SELECT * FROM action_items WHERE meeting_id = ?',
                    (meeting.id,)
                )
                meeting.action_items = [
                    self._row_to_action_item(r) for r in cursor.fetchall()
                ]
                meetings.append(meeting)
            
            # 本周完成的任务
            cursor.execute('''
                SELECT * FROM action_items 
                WHERE completed_at >= ? AND completed_at < ?
            ''', (week_start.isoformat(), week_end.isoformat()))
            completed = [self._row_to_action_item(r) for r in cursor.fetchall()]
            
            # 待处理任务
            pending = self.get_pending_tasks()
            
            # 逾期任务
            overdue = self.get_overdue_tasks()
            
            return WeeklyReport(
                week_start=week_start.strftime('%Y-%m-%d'),
                week_end=week_end.strftime('%Y-%m-%d'),
                completed_tasks=completed,
                pending_tasks=pending,
                overdue_tasks=overdue,
                new_meetings=meetings
            )
    
    def _row_to_meeting(self, row: sqlite3.Row) -> Meeting:
        """将数据库行转换为 Meeting 对象"""
        return Meeting(
            id=row['id'],
            title=row['title'] or '',
            date=row['date'],
            participants=json.loads(row['participants'] or '[]'),
            raw_content=row['raw_content'] or '',
            summary=row['summary'] or '',
            key_decisions=json.loads(row['key_decisions'] or '[]'),
            next_meeting=row['next_meeting'],
            notes=json.loads(row['notes'] or '[]'),
            created_at=row['created_at'],
            updated_at=row['updated_at'],
            processed=bool(row['processed'])
        )
    
    def _row_to_action_item(self, row: sqlite3.Row) -> ActionItem:
        """将数据库行转换为 ActionItem 对象"""
        return ActionItem(
            id=row['id'],
            description=row['description'] or '',
            owner=row['owner'] or '',
            deadline=row['deadline'],
            status=TaskStatus(row['status']),
            priority=row['priority'],
            created_at=row['created_at'],
            completed_at=row['completed_at'],
            github_issue_url=row['github_issue_url']
        )
    
    def delete_meeting(self, meeting_id: str):
        """删除会议记录"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM action_items WHERE meeting_id = ?', (meeting_id,))
            cursor.execute('DELETE FROM meetings WHERE id = ?', (meeting_id,))
            conn.commit()
    
    def search_meetings(self, keyword: str) -> List[Meeting]:
        """搜索会议"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM meetings 
                WHERE title LIKE ? OR summary LIKE ? OR raw_content LIKE ?
                ORDER BY date DESC
            ''', (f'%{keyword}%', f'%{keyword}%', f'%{keyword}%'))
            
            meetings = []
            for row in cursor.fetchall():
                meeting = self._row_to_meeting(row)
                cursor.execute(
                    'SELECT * FROM action_items WHERE meeting_id = ?',
                    (meeting.id,)
                )
                meeting.action_items = [
                    self._row_to_action_item(r) for r in cursor.fetchall()
                ]
                meetings.append(meeting)
            
            return meetings
