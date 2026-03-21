"""
GCC Meeting Assistant - LLM 引擎

Author: maxbay
Email: xcbai25@stu.pku.edu.cn
"""
import json
import re
from typing import Dict, List, Any, Optional
from dataclasses import asdict

from models import Meeting, ActionItem, TaskStatus, Priority


class LLMEngine:
    """LLM 处理引擎 - 支持多种 LLM 提供商"""
    
    def __init__(self, provider: str = "rule_based", api_key: Optional[str] = None, model: str = "gpt-3.5-turbo"):
        """
        初始化 LLM 引擎
        
        Args:
            provider: LLM 提供商 (openai, anthropic, rule_based)
            api_key: API 密钥
            model: 模型名称
        """
        self.provider = provider
        self.api_key = api_key
        self.model = model
        
        # 初始化客户端
        if provider == "openai" and api_key:
            try:
                import openai
                self.client = openai.OpenAI(api_key=api_key)
            except ImportError:
                print("[警告] OpenAI 包未安装，使用 rule_based 模式")
                self.provider = "rule_based"
                self.client = None
        elif provider == "anthropic" and api_key:
            try:
                import anthropic
                self.client = anthropic.Anthropic(api_key=api_key)
            except ImportError:
                print("[警告] Anthropic 包未安装，使用 rule_based 模式")
                self.provider = "rule_based"
                self.client = None
        else:
            self.client = None
    
    def process_meeting(self, content: str, title: str = "", participants: List[str] = None) -> Meeting:
        """
        处理会议内容，提取结构化信息
        
        Args:
            content: 会议原始内容
            title: 会议标题
            participants: 参会人员列表
            
        Returns:
            Meeting 对象
        """
        meeting = Meeting(
            title=title,
            raw_content=content,
            participants=participants or []
        )
        
        if self.provider == "rule_based":
            # 使用规则引擎（无需 API）
            result = self._rule_based_extraction(content)
        else:
            # 使用 LLM API
            result = self._llm_extraction(content)
        
        # 填充会议信息
        meeting.summary = result.get("summary", "")
        meeting.key_decisions = result.get("key_decisions", [])
        meeting.next_meeting = result.get("next_meeting")
        meeting.notes = result.get("notes", [])
        
        # 创建行动项
        for item_data in result.get("action_items", []):
            action_item = ActionItem(
                description=item_data.get("description", ""),
                owner=item_data.get("owner", ""),
                deadline=item_data.get("deadline"),
                priority=Priority(item_data.get("priority", "medium"))
            )
            meeting.action_items.append(action_item)
        
        meeting.processed = True
        return meeting
    
    def _rule_based_extraction(self, content: str) -> Dict[str, Any]:
        """
        基于规则的提取（无需 API，适合演示和测试）
        """
        result = {
            "summary": "",
            "key_decisions": [],
            "action_items": [],
            "next_meeting": None,
            "notes": []
        }
        
        lines = content.split('\n')
        current_section = None
        
        # 提取摘要（前3句话）
        sentences = re.split(r'[。！？.!?]', content)
        result["summary"] = '。'.join(s.strip() for s in sentences[:3] if s.strip()) + '。'
        
        # 提取关键决策
        decision_patterns = [
            r'(?:决定|决议|确定|同意|通过)[：:]\s*(.+?)(?:\n|$)',
            r'(?:我们|大家|会议)[决定同意通过][了]?\s*(.+?)(?:\n|$)',
        ]
        for pattern in decision_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            result["key_decisions"].extend(matches)
        
        # 提取行动项
        action_patterns = [
            r'(?:任务|行动|TODO|Action)[：:]\s*(.+?)(?:\n|$)',
            r'(.+?)(?:负责|承担|完成)(.+?)(?:工作|任务)',
            r'(.+?)[:：]\s*(.+?)(?:截止日期| deadline| 在\d{1,2}[月/]\d{1,2}[日]?)',
        ]
        
        # 简单提取：找 "人名 + 动词 + 任务" 的模式
        name_pattern = r'([A-Z][a-z]+|[\u4e00-\u9fa5]{2,4})'
        action_verbs = ['负责', '完成', '处理', '准备', '撰写', '审核', '联系', '协调']
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 查找行动项
            for verb in action_verbs:
                if verb in line:
                    # 尝试提取负责人
                    parts = line.split(verb)
                    if len(parts) >= 2:
                        owner = parts[0].strip()[:20]  # 限制长度
                        task = parts[1].strip()[:100]
                        
                        # 提取截止日期
                        deadline = self._extract_deadline(line)
                        
                        result["action_items"].append({
                            "description": task or line,
                            "owner": owner if len(owner) < 20 else "",
                            "deadline": deadline,
                            "priority": "medium"
                        })
                        break
        
        # 提取下次会议
        next_meeting_patterns = [
            r'(?:下次|下一次|下回)[会议]?[在]?\s*(\d{1,2}[月/]\d{1,2}[日]?[^\n]*)',
            r'(?:next meeting|next week)[：:]?\s*(.+?)(?:\n|$)',
        ]
        for pattern in next_meeting_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                result["next_meeting"] = match.group(1).strip()
                break
        
        # 去重
        result["key_decisions"] = list(set(result["key_decisions"]))[:10]  # 最多10条
        result["action_items"] = self._deduplicate_actions(result["action_items"])
        
        return result
    
    def _llm_extraction(self, content: str) -> Dict[str, Any]:
        """
        使用 LLM API 提取信息
        """
        prompt = f"""请分析以下会议内容，提取结构化信息并以 JSON 格式返回：

会议内容：
{content}

请提取以下信息并返回 JSON：
{{
    "summary": "会议摘要（2-3句话）",
    "key_decisions": ["决策1", "决策2", ...],
    "action_items": [
        {{
            "description": "任务描述",
            "owner": "负责人姓名",
            "deadline": "截止日期（YYYY-MM-DD格式或描述）",
            "priority": "high/medium/low"
        }}
    ],
    "next_meeting": "下次会议时间（如果有）",
    "notes": ["其他备注"]
}}

只返回 JSON，不要其他内容。"""
        
        try:
            if self.provider == "openai":
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "你是一个专业的会议记录助手，擅长提取会议中的关键信息。"},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3
                )
                result_text = response.choices[0].message.content
            
            elif self.provider == "anthropic":
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=2000,
                    messages=[
                        {"role": "user", "content": prompt}
                    ]
                )
                result_text = response.content[0].text
            
            else:
                return self._rule_based_extraction(content)
            
            # 解析 JSON
            # 清理可能的 markdown 代码块
            result_text = re.sub(r'```json\s*', '', result_text)
            result_text = re.sub(r'```\s*', '', result_text)
            
            return json.loads(result_text)
            
        except Exception as e:
            print(f"[警告] LLM API 调用失败: {e}，使用 rule_based 模式")
            return self._rule_based_extraction(content)
    
    def _extract_deadline(self, text: str) -> Optional[str]:
        """从文本中提取截止日期"""
        # 中文日期模式
        patterns = [
            r'(\d{4})[年/-](\d{1,2})[月/-](\d{1,2})[日]?',
            r'(\d{1,2})[月/-](\d{1,2})[日]?',
            r'下[个]?周?([一二三四五六日])',
            r'([下本])周([一二三四五六日])',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                # 简化处理，返回原始文本
                return match.group(0)
        
        return None
    
    def _deduplicate_actions(self, actions: List[Dict]) -> List[Dict]:
        """去重行动项"""
        seen = set()
        unique_actions = []
        
        for action in actions:
            key = action.get("description", "")[:30]
            if key and key not in seen:
                seen.add(key)
                unique_actions.append(action)
        
        return unique_actions[:20]  # 最多20条
    
    def generate_summary(self, meetings: List[Meeting]) -> str:
        """
        生成多会议的汇总摘要
        """
        total_tasks = sum(len(m.action_items) for m in meetings)
        completed_tasks = sum(
            sum(1 for item in m.action_items if item.status == TaskStatus.COMPLETED)
            for m in meetings
        )
        overdue_tasks = sum(len(m.get_overdue_tasks()) for m in meetings)
        
        summary = f"""## 会议统计

- 会议总数: {len(meetings)}
- 总任务数: {total_tasks}
- 已完成: {completed_tasks}
- 逾期任务: {overdue_tasks}

## 关键决策汇总
"""
        all_decisions = []
        for m in meetings:
            all_decisions.extend(m.key_decisions)
        
        for i, decision in enumerate(all_decisions[:10], 1):
            summary += f"{i}. {decision}\n"
        
        return summary


# 便捷函数
def process_meeting(content: str, title: str = "", provider: str = "rule_based") -> Meeting:
    """
    快速处理会议内容
    
    示例:
        meeting = process_meeting("会议内容...", "周会")
        print(meeting.to_markdown())
    """
    engine = LLMEngine(provider=provider)
    return engine.process_meeting(content, title)
