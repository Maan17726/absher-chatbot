import json
from typing import Dict, Any


class ExecutionResult:
    def __init__(self, success: bool, message: str, reference: str = None, extra: Dict[str, Any] = None):
        self.success = success
        self.message = message
        self.reference = reference
        self.extra = extra or {}

    def to_dict(self):
        return {
            "success": self.success,
            "message": self.message,
            "reference": self.reference,
            "extra": self.extra
        }


class Executor:
    """
    Executes real government-like actions:
    - Pay violations
    - Deduct wallet balance
    - Update user state
    """

    def __init__(self, db_path: str):
        self.db_path = db_path

    # -----------------------------
    # Utilities
    # -----------------------------

    def _load_db(self):
        with open(self.db_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_db(self, db):
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)

    # -----------------------------
    # Main Execution
    # -----------------------------

    def execute(self, action_key: str, payload: dict) -> ExecutionResult:

        if action_key == "pay_violations":
            return self._pay_violations()

        return ExecutionResult(
            success=False,
            message="الإجراء غير معروف"
        )

    # -----------------------------
    # Actions
    # -----------------------------

    def _pay_violations(self) -> ExecutionResult:
        db = self._load_db()
        user = db["user_profile"]

        unpaid = [v for v in user.get("violations", []) if v["status"] == "unpaid"]

        if not unpaid:
            return ExecutionResult(
                success=False,
                message="لا توجد مخالفات غير مسددة"
            )

        total_amount = sum(v["amount"] for v in unpaid)
        wallet_balance = user["wallet"]["balance"]

        if wallet_balance < total_amount:
            return ExecutionResult(
                success=False,
                message="الرصيد غير كافٍ لسداد المخالفات",
                extra={
                    "required": total_amount,
                    "available": wallet_balance
                }
            )

        # Deduct balance
        user["wallet"]["balance"] -= total_amount

        # Mark violations as paid
        for v in unpaid:
            v["status"] = "paid"

        self._save_db(db)

        return ExecutionResult(
            success=True,
            message="تم سداد جميع المخالفات بنجاح",
            reference="ABS-PAY-2025-001",
            extra={
                "paid_amount": total_amount,
                "remaining_balance": user["wallet"]["balance"]
            }
        )
