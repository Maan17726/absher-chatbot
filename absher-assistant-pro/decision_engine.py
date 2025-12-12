import os
import json
import requests
from typing import List, Dict, Any


class Decision:
    def __init__(self, service_name, eligible, summary, reasons, actions):
        self.service_name = service_name
        self.eligible = eligible
        self.summary = summary
        self.reasons = reasons
        self.actions = actions

    def to_dict(self):
        return {
            "service": self.service_name,
            "eligible": self.eligible,
            "summary": self.summary,
            "reasons": self.reasons,
            "actions": self.actions
        }


class DecisionEngine:
    """
    Government-grade decision engine
    """

    def __init__(self):
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        self.base_url = os.getenv("DEEPSEEK_BASE_URL")
        self.model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    def evaluate(self, question: str, user_db: Dict[str, Any], rag_results: List[Dict[str, Any]]) -> Decision:

        user = user_db["user_profile"]
        unpaid = [v for v in user.get("violations", []) if v["status"] == "unpaid"]

        reasons = []
        actions = []

        # Example logic
        if unpaid:
            reasons.append(f"يوجد {len(unpaid)} مخالفة مرورية غير مسددة")
            actions.append({
                "key": "pay_violations",
                "label": "سداد المخالفات الآن",
                "requires_confirmation": True
            })

            return Decision(
                service_name=self._infer_service(question),
                eligible=False,
                summary="لا يمكن تنفيذ الخدمة لوجود مخالفات غير مسددة",
                reasons=reasons,
                actions=actions
            )

        return Decision(
            service_name=self._infer_service(question),
            eligible=True,
            summary="أنت مؤهل لتنفيذ الخدمة",
            reasons=["جميع الشروط النظامية مستوفاة"],
            actions=[{
                "key": "execute_service",
                "label": "تنفيذ الإجراء الآن",
                "requires_confirmation": True
            }]
        )

    def _infer_service(self, question: str) -> str:
        if "سفر" in question:
            return "السفر خارج المملكة"
        if "جواز" in question:
            return "تجديد جواز السفر"
        return "خدمة من خدمات أبشر"
