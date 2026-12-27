#!/usr/bin/env python3
"""Ask the owner before a tool call that publishes, sends, spends or deletes.

A safety net, not a sandbox: it recognises known names and commands only.
"""
import json
import re
import sys

# Always ask, whatever else the tool name says.
STRONG = {"publish", "send", "delete", "trash", "remove", "pay", "charge", "purchase",
          "buy", "checkout", "refund", "invite", "share", "deploy", "transfer", "license"}
# Ask unless the name also shows that the call only reads or drafts.
WEAK = {"post", "reply", "respond", "order", "invoice", "payment", "subscription",
        "generate", "connect", "register"}
READ = {"get", "list", "search", "read", "find", "show", "status", "preview", "draft",
        "best", "analytics", "permission", "estimate"}
EXACT = {"vidiq_update_video", "vidiq_update_video_thumbnail", "create_event", "update_event"}
# These only touch the owner's own private session, notes and pages.
SKIP_SERVERS = {"memory", "claude-artifacts", "claude-code-remote"}

COMMANDS = re.compile(
    r"\bgit\b[^\n;&|]*\bpush\b"
    r"|\bgh\s+(pr|issue|release|repo)\s+(create|merge|delete|edit|comment|close)\b"
    r"|\bgh\s+api\b.*(-X|--method|-f|-F|--field|--input)\b"
    r"|\b(npm|pnpm|yarn|cargo)\s+publish\b|\btwine\s+upload\b|\bdocker\s+push\b"
    r"|\b(vercel|netlify|wrangler|firebase|flyctl|heroku|stripe|sendmail)\b"
    r"|\bcurl\b.*(\s-X\s*(POST|PUT|PATCH|DELETE)|\s--request[ =](POST|PUT|PATCH|DELETE)"
    r"|\s-d\b|\s--data|\s--json\b|\s-F\b|\s--form|\s-T\b|\s--upload-file)",
    re.S,
)


def needs_approval(tool, tool_input):
    if tool == "Bash":
        return bool(COMMANDS.search(tool_input.get("command", "")))
    parts = tool.split("__", 2)
    if len(parts) != 3 or parts[1] in SKIP_SERVERS:
        return False
    name = parts[2]
    words = {w.lower() for w in re.findall(r"[A-Z]?[a-z]+|[A-Z]+", name)}
    if name in EXACT or words & STRONG:
        return True
    return bool(words & WEAK) and not words & READ


def main():
    try:
        call = json.load(sys.stdin)
        ask = needs_approval(call.get("tool_name", ""), call.get("tool_input") or {})
    except Exception:
        ask = True  # When the call can't be read, let the owner decide.
    if ask:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": "بوابة الموافقة: هذه الخطوة قد تنشر أو ترسل أو تدفع أو تحذف. هل توافق؟",
        }}, ensure_ascii=False))


if __name__ == "__main__":
    main()
