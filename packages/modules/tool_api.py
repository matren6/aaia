"""
Tool API — Flask Blueprint exposing localhost-only endpoints for sandboxed tools.

Sandboxed tools cannot import AAIA modules directly. This Blueprint provides a
minimal HTTP interface so tools can interact with core services safely:

  POST /tool_api/log         → Scribe.log_action()
  POST /tool_api/llm         → ModelRouter.call_model() → {"response": ...}
  GET  /tool_api/goals       → GoalSystem.get_active_goals() → [{...}, ...]
  POST /tool_api/transaction → EconomicManager.record_transaction()

The Blueprint is bound to 127.0.0.1 only via the Flask app host config.
All errors are caught and returned as JSON — they never crash the sandbox.
"""
from __future__ import annotations

from flask import Blueprint, jsonify, request


def create_tool_api_blueprint(scribe, router, economics, goals):
    """
    Create and return the Tool API Blueprint.

    Args:
        scribe:     Scribe instance for action logging.
        router:     ModelRouter instance for LLM calls.
        economics:  EconomicManager instance for transactions.
        goals:      GoalSystem instance for active goals.
    """
    bp = Blueprint('tool_api', __name__)

    # ------------------------------------------------------------------
    # POST /log
    # ------------------------------------------------------------------

    @bp.route('/log', methods=['POST'])
    def log_action():
        """Log an action from a sandboxed tool via Scribe."""
        data = request.get_json(silent=True) or {}
        action = data.get('action')
        if not action:
            return jsonify({'status': 'error', 'message': "'action' is required"}), 400
        reasoning = data.get('reasoning', '')
        outcome = data.get('outcome', '')
        try:
            scribe.log_action(action, reasoning, outcome)
            return jsonify({'status': 'ok'})
        except Exception as exc:
            return jsonify({'status': 'error', 'message': str(exc)}), 500

    # ------------------------------------------------------------------
    # POST /llm
    # ------------------------------------------------------------------

    @bp.route('/llm', methods=['POST'])
    def call_llm():
        """Forward a prompt to ModelRouter and return the response."""
        data = request.get_json(silent=True) or {}
        prompt = data.get('prompt')
        if not prompt:
            return jsonify({'status': 'error', 'message': "'prompt' is required"}), 400
        system_prompt = data.get('system_prompt', '')
        task_type = data.get('task_type', 'general')
        try:
            response = router.call_model(
                prompt,
                system_prompt=system_prompt,
                task_type=task_type
            )
            # call_model may return a response object or a string
            if hasattr(response, 'content'):
                text = response.content
            else:
                text = str(response)
            return jsonify({'status': 'ok', 'response': text})
        except Exception as exc:
            return jsonify({'status': 'error', 'message': str(exc)}), 500

    # ------------------------------------------------------------------
    # GET /goals
    # ------------------------------------------------------------------

    @bp.route('/goals', methods=['GET'])
    def get_goals():
        """Return the current list of active goals as a JSON array."""
        try:
            active = goals.get_active_goals()
            return jsonify(active)
        except Exception as exc:
            return jsonify([]), 200  # degrade gracefully — never 500 to tools

    # ------------------------------------------------------------------
    # POST /transaction
    # ------------------------------------------------------------------

    @bp.route('/transaction', methods=['POST'])
    def record_transaction():
        """Record an economic transaction from a sandboxed tool."""
        data = request.get_json(silent=True) or {}
        amount = data.get('amount')
        if amount is None:
            return jsonify({'status': 'error', 'message': "'amount' is required"}), 400
        description = data.get('description', '')
        try:
            result = economics.record_transaction(description, amount)
            return jsonify({'status': 'ok', 'result': result})
        except Exception as exc:
            return jsonify({'status': 'error', 'message': str(exc)}), 500

    return bp
