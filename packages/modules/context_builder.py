"""
ContextBuilder — assembles a compact context block for every LLM call.

Default payload (until WIP.md §1 context taxonomy is resolved):
  - Active hierarchy tier
  - Current balance
  - Top 3 active goals
  - Last 3 action_log entries

build() enforces a 500-token budget (~2000 chars) by truncating.
"""
from __future__ import annotations

_TOKEN_CHAR_RATIO = 4        # approximate chars per token
_MAX_TOKENS = 500
_MAX_CHARS = _MAX_TOKENS * _TOKEN_CHAR_RATIO


class ContextBuilder:
    """Assembles a system-state context string prepended to every LLM prompt."""

    def __init__(self, scribe, economics, goals, hierarchy):
        self.scribe = scribe
        self.economics = economics
        self.goals = goals
        self.hierarchy = hierarchy

    def build(self, category: str = "general", query: str = "") -> str:
        """Return a formatted context block under 500 tokens."""
        parts = []

        # 1 — Active hierarchy tier
        try:
            tier_info = self.hierarchy.get_current_tier()
            if isinstance(tier_info, dict):
                tier_num = tier_info.get("tier", "?")
                tier_name = tier_info.get("name", "")
            else:
                tier_num, tier_name = tier_info, ""
            parts.append(f"[Tier {tier_num} — {tier_name}]")
        except Exception:
            parts.append("[Tier: unknown]")

        # 2 — Current balance
        try:
            balance = self.economics.get_balance()
            parts.append(f"Balance: ${balance:.2f}")
        except Exception:
            parts.append("Balance: unknown")

        # 3 — Top 3 active goals
        try:
            active_goals = (self.goals.get_active_goals() or [])[:3]
            if active_goals:
                goal_lines = [
                    f"  - {g.get('goal_text', g.get('title', '?'))}"
                    for g in active_goals
                ]
                parts.append("Goals:\n" + "\n".join(goal_lines))
        except Exception:
            pass

        # 4 — Last 3 action_log entries
        try:
            rows = self.scribe.db.query(
                "SELECT action, outcome FROM action_log "
                "ORDER BY id DESC LIMIT 3"
            )
            if rows:
                action_lines = [
                    f"  - {row['action']}: {row['outcome']}" for row in rows
                ]
                parts.append("Recent actions:\n" + "\n".join(action_lines))
        except Exception:
            pass

        context = "\n".join(parts)

        # Enforce token budget by truncation
        if len(context) > _MAX_CHARS:
            context = context[:_MAX_CHARS - 3] + "..."

        return context
