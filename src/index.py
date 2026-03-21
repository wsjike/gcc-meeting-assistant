"""
GCC Meeting Assistant - OpenClaw Skill 主入口

Author: maxbay
Email: xcbai25@stu.pku.edu.cn
"""
import sys
import json
from typing import Dict, Any, List

from config import Config
from llm_engine import LLMEngine
from database import Database
from github_integration import GitHubIntegration
from reminder import ReminderSystem, print_reminder
from models import TaskStatus


class GCCMeetingSkill:
    """
    GCC Meeting Assistant Skill
    
    OpenClaw 标准接口实现
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化 Skill
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        self.db = Database()
        
        # 初始化 LLM 引擎
        self.llm = LLMEngine(
            provider=self.config.get("llm_provider", "rule_based"),
            api_key=self.config.get("openai_api_key"),
            model="gpt-3.5-turbo"
        )
        
        # 初始化 GitHub 集成
        self.github = GitHubIntegration(
            token=self.config.get("github_token"),
            repo=self.config.get("github_repo")
        )
    
    def process_meeting(
        self, 
        content: str, 
        title: str = "",
        participants: List[str] = None
    ) -> Dict[str, Any]:
        """
        处理会议内容
        
        Args:
            content: 会议原始内容
            title: 会议标题
            participants: 参会人员
            
        Returns:
            处理结果
        """
        meeting = self.llm.process_meeting(content, title, participants or [])
        meeting_id = self.db.save_meeting(meeting)
        
        return {
            "meeting_id": meeting_id,
            "title": meeting.title,
            "summary": meeting.summary,
            "key_decisions": meeting.key_decisions,
            "action_items": [
                {
                    "id": item.id,
                    "description": item.description,
                    "owner": item.owner,
                    "deadline": item.deadline,
                    "priority": item.priority.value
                }
                for item in meeting.action_items
            ],
            "next_meeting": meeting.next_meeting,
            "markdown": meeting.to_markdown()
        }
    
    def get_tasks(self, status: str = "pending") -> Dict[str, Any]:
        """
        获取任务列表
        
        Args:
            status: 任务状态 (all/pending/overdue)
            
        Returns:
            任务列表
        """
        if status == "overdue":
            tasks = self.db.get_overdue_tasks()
        elif status == "all":
            meetings = self.db.get_all_meetings()
            tasks = []
            for m in meetings:
                tasks.extend(m.action_items)
        else:
            tasks = self.db.get_pending_tasks()
        
        return {
            "total": len(tasks),
            "tasks": [
                {
                    "id": task.id,
                    "description": task.description,
                    "owner": task.owner,
                    "deadline": task.deadline,
                    "status": task.status.value,
                    "days_until": task.days_until_deadline()
                }
                for task in tasks
            ]
        }
    
    def complete_task(self, task_id: str) -> Dict[str, Any]:
        """
        标记任务完成
        
        Args:
            task_id: 任务ID
            
        Returns:
            操作结果
        """
        from datetime import datetime
        self.db.update_task_status(task_id, TaskStatus.COMPLETED, datetime.now().isoformat())
        
        return {
            "success": True,
            "task_id": task_id,
            "message": "任务已标记为完成"
        }
    
    def generate_report(self, report_type: str = "weekly") -> Dict[str, Any]:
        """
        生成报告
        
        Args:
            report_type: 报告类型 (daily/weekly)
            
        Returns:
            报告内容
        """
        from datetime import datetime
        
        if report_type == "daily":
            # 生成日报
            reminder = ReminderSystem()
            reminder.db = self.db
            markdown = reminder.get_daily_report()
        else:
            # 生成周报
            today = datetime.now()
            report = self.db.get_weekly_report_data(today)
            markdown = report.to_markdown()
        
        return {
            "type": report_type,
            "markdown": markdown
        }
    
    def create_github_issues(self, meeting_id: str) -> Dict[str, Any]:
        """
        为会议任务创建 GitHub Issues
        
        Args:
            meeting_id: 会议ID
            
        Returns:
            创建结果
        """
        meeting = self.db.get_meeting(meeting_id)
        
        if not meeting:
            return {
                "success": False,
                "error": "会议不存在"
            }
        
        if not self.github.is_configured():
            # 模拟模式
            results = []
            for task in meeting.action_items:
                result = self.github.simulate_create_issue(task, meeting)
                if result["success"]:
                    task.github_issue_url = result["issue_url"]
                    self.db.update_task_github_url(task.id, result["issue_url"])
                results.append(result)
            
            return {
                "success": True,
                "simulated": True,
                "total": len(results),
                "created": sum(1 for r in results if r.get("success")),
                "results": results
            }
        
        # 实际创建
        result = self.github.batch_create_issues(meeting)
        
        # 更新数据库
        if result.get("success"):
            for task in meeting.action_items:
                if task.github_issue_url:
                    self.db.update_task_github_url(task.id, task.github_issue_url)
        
        return result
    
    def handle(self, tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理工具调用
        
        Args:
            tool_name: 工具名称
            params: 工具参数
            
        Returns:
            执行结果
        """
        try:
            if tool_name == "process_meeting":
                return {
                    "success": True,
                    "data": self.process_meeting(
                        params.get("content", ""),
                        params.get("title", ""),
                        params.get("participants", [])
                    )
                }
            
            elif tool_name == "get_tasks":
                return {
                    "success": True,
                    "data": self.get_tasks(params.get("status", "pending"))
                }
            
            elif tool_name == "complete_task":
                return {
                    "success": True,
                    "data": self.complete_task(params.get("task_id", ""))
                }
            
            elif tool_name == "generate_report":
                return {
                    "success": True,
                    "data": self.generate_report(params.get("type", "weekly"))
                }
            
            elif tool_name == "create_github_issues":
                return {
                    "success": True,
                    "data": self.create_github_issues(params.get("meeting_id", ""))
                }
            
            else:
                return {
                    "success": False,
                    "error": f"Unknown tool: {tool_name}"
                }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }


# OpenClaw 标准接口
def main():
    """命令行入口"""
    if len(sys.argv) > 1:
        input_data = json.loads(sys.argv[1])
    else:
        input_data = json.load(sys.stdin)
    
    tool_name = input_data.get("tool")
    params = input_data.get("params", {})
    config = input_data.get("config", {})
    
    skill = GCCMeetingSkill(config)
    result = skill.handle(tool_name, params)
    
    print(json.dumps(result, ensure_ascii=False))


# 便捷函数
def quick_process(content: str, title: str = "") -> Dict[str, Any]:
    """快速处理会议"""
    skill = GCCMeetingSkill()
    return skill.process_meeting(content, title)


def quick_tasks(status: str = "pending") -> Dict[str, Any]:
    """快速获取任务"""
    skill = GCCMeetingSkill()
    return skill.get_tasks(status)


if __name__ == "__main__":
    main()
