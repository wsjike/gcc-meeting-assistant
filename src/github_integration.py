"""
GCC Meeting Assistant - GitHub 集成

Author: maxbay
Email: xcbai25@stu.pku.edu.cn
"""
import json
import re
from typing import Optional, Dict, Any
from datetime import datetime

from models import ActionItem, Meeting


class GitHubIntegration:
    """GitHub 集成 - 创建 Issue、PR 等"""
    
    def __init__(self, token: Optional[str] = None, repo: Optional[str] = None):
        """
        初始化 GitHub 集成
        
        Args:
            token: GitHub Personal Access Token
            repo: 仓库名 (格式: owner/repo)
        """
        self.token = token
        self.repo = repo
        self.base_url = "https://api.github.com"
        
        # 尝试导入 requests
        try:
            import requests
            self.session = requests.Session()
            if token:
                self.session.headers.update({
                    "Authorization": f"token {token}",
                    "Accept": "application/vnd.github.v3+json"
                })
        except ImportError:
            self.session = None
    
    def is_configured(self) -> bool:
        """检查是否已配置"""
        return self.token is not None and self.repo is not None and self.session is not None
    
    def create_issue_from_task(
        self, 
        task: ActionItem, 
        meeting: Meeting,
        labels: list = None
    ) -> Dict[str, Any]:
        """
        从任务创建 GitHub Issue
        
        Args:
            task: 任务对象
            meeting: 关联的会议
            labels: Issue 标签列表
            
        Returns:
            创建结果
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "GitHub 未配置，请设置 GITHUB_TOKEN 和 GITHUB_REPO"
            }
        
        # 构建 Issue 内容
        title = task.description[:100]  # 限制长度
        if len(task.description) > 100:
            title += "..."
        
        body = self._build_issue_body(task, meeting)
        
        # 构建请求
        url = f"{self.base_url}/repos/{self.repo}/issues"
        
        payload = {
            "title": title,
            "body": body,
            "labels": labels or ["meeting-action"]
        }
        
        # 如果有负责人，尝试 @ 他们
        if task.owner:
            # 尝试将名字映射到 GitHub username
            github_user = self._map_name_to_github(task.owner)
            if github_user:
                payload["assignees"] = [github_user]
        
        try:
            response = self.session.post(url, json=payload)
            
            if response.status_code == 201:
                data = response.json()
                return {
                    "success": True,
                    "issue_number": data["number"],
                    "issue_url": data["html_url"],
                    "title": data["title"]
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API 错误: {response.status_code}",
                    "details": response.text
                }
        
        except Exception as e:
            return {
                "success": False,
                "error": f"请求失败: {str(e)}"
            }
    
    def _build_issue_body(self, task: ActionItem, meeting: Meeting) -> str:
        """构建 Issue 正文"""
        body = f"""## 任务描述
{task.description}

## 来源
- **会议**: {meeting.title or '未命名会议'}
- **会议日期**: {datetime.fromisoformat(meeting.date).strftime('%Y-%m-%d %H:%M')}
- **负责人**: {task.owner or '未分配'}
- **截止日期**: {task.deadline or '未设定'}
- **优先级**: {task.priority.value}

## 会议摘要
{meeting.summary[:500] if meeting.summary else '（无）'}

---
*此 Issue 由 GCC Meeting Assistant 自动创建*
"""
        return body
    
    def _map_name_to_github(self, name: str) -> Optional[str]:
        """
        将名字映射到 GitHub username
        实际使用时可以从配置文件或数据库查询
        """
        # 简单的映射表（示例）
        mapping = {
            "alice": "alice",
            "bob": "bob",
            "carol": "carol",
            "david": "david",
            "张三": "zhangsan",
            "李四": "lisi",
            "王五": "wangwu",
        }
        
        # 清理名字
        clean_name = name.strip().lower()
        clean_name = re.sub(r'[^\w\u4e00-\u9fa5]', '', clean_name)
        
        return mapping.get(clean_name)
    
    def batch_create_issues(
        self, 
        meeting: Meeting,
        create_for_completed: bool = False
    ) -> Dict[str, Any]:
        """
        为会议中的所有任务批量创建 Issue
        
        Args:
            meeting: 会议对象
            create_for_completed: 是否为已完成的任务也创建 Issue
            
        Returns:
            批量创建结果
        """
        if not self.is_configured():
            return {
                "success": False,
                "error": "GitHub 未配置"
            }
        
        results = []
        success_count = 0
        
        for task in meeting.action_items:
            # 跳过已完成的任务（除非指定创建）
            if task.status.value == "completed" and not create_for_completed:
                continue
            
            # 跳过已有 GitHub Issue 的任务
            if task.github_issue_url:
                results.append({
                    "task": task.description[:50],
                    "skipped": True,
                    "reason": "已有 GitHub Issue"
                })
                continue
            
            # 创建 Issue
            result = self.create_issue_from_task(task, meeting)
            
            if result.get("success"):
                success_count += 1
                # 更新任务的 GitHub URL
                task.github_issue_url = result["issue_url"]
            
            results.append({
                "task": task.description[:50],
                "success": result.get("success"),
                "issue_url": result.get("issue_url"),
                "error": result.get("error")
            })
        
        return {
            "success": success_count > 0,
            "total": len(results),
            "created": success_count,
            "results": results
        }
    
    def get_issue_status(self, issue_number: int) -> Dict[str, Any]:
        """获取 Issue 状态"""
        if not self.is_configured():
            return {"error": "GitHub 未配置"}
        
        url = f"{self.base_url}/repos/{self.repo}/issues/{issue_number}"
        
        try:
            response = self.session.get(url)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "number": data["number"],
                    "title": data["title"],
                    "state": data["state"],
                    "assignees": [a["login"] for a in data["assignees"]],
                    "labels": [l["name"] for l in data["labels"]],
                    "updated_at": data["updated_at"]
                }
            else:
                return {
                    "success": False,
                    "error": f"API 错误: {response.status_code}"
                }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def close_issue(self, issue_number: int) -> Dict[str, Any]:
        """关闭 Issue"""
        if not self.is_configured():
            return {"error": "GitHub 未配置"}
        
        url = f"{self.base_url}/repos/{self.repo}/issues/{issue_number}"
        
        try:
            response = self.session.patch(url, json={"state": "closed"})
            
            if response.status_code == 200:
                return {
                    "success": True,
                    "message": f"Issue #{issue_number} 已关闭"
                }
            else:
                return {
                    "success": False,
                    "error": f"API 错误: {response.status_code}"
                }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def simulate_create_issue(
        self, 
        task: ActionItem, 
        meeting: Meeting
    ) -> Dict[str, Any]:
        """
        模拟创建 Issue（用于演示，不实际调用 API）
        """
        import random
        
        issue_number = random.randint(100, 999)
        
        return {
            "success": True,
            "simulated": True,
            "issue_number": issue_number,
            "issue_url": f"https://github.com/{self.repo or 'example/repo'}/issues/{issue_number}",
            "title": task.description[:80],
            "message": "[模拟模式] Issue 创建成功"
        }


# 便捷函数
def create_github_issue(
    task: ActionItem,
    meeting: Meeting,
    token: str = None,
    repo: str = None
) -> Dict[str, Any]:
    """
    快速创建 GitHub Issue
    
    示例:
        result = create_github_issue(task, meeting, "ghp_xxx", "owner/repo")
        if result["success"]:
            print(f"Issue 创建成功: {result['issue_url']}")
    """
    github = GitHubIntegration(token=token, repo=repo)
    return github.create_issue_from_task(task, meeting)
