"""Text-only model calls through the installed OpenCode v2 CLI.

Each call uses a private, short-lived server. No HTTP client impersonation,
shared OpenCode service, shell invocation, or model fallback is used here.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".runtime" / "opencode"


class OpenCodeError(RuntimeError):
    """An OpenCode call failed; never automatically resubmit the prompt."""


def executable() -> str:
    configured = os.getenv("OPENCODE_BIN", "").strip()
    candidate = configured or shutil.which("opencode") or str(Path.home() / ".opencode/bin/opencode")
    path = Path(candidate).expanduser()
    if not path.is_absolute():
        found = shutil.which(str(path))
        if found:
            path = Path(found)
    if not path.is_file() or not os.access(path, os.X_OK):
        raise OpenCodeError("OpenCode CLI not found. Set OPENCODE_BIN to its executable path.")
    return str(path.resolve())


def model_id(model: str) -> str:
    # Use the native OpenCode provider, never a different provider or fallback.
    if not model.startswith("opencode/") or not model.split("/", 1)[1].strip():
        raise OpenCodeError("LLM_MODEL must be a native OpenCode model, e.g. opencode/deepseek-v4.1-flash-free")
    return model


def config(system: str, max_tokens: int, model: str) -> dict:
    return {
        "$schema": "https://opencode.ai/config.json",
        "model": model,
        "update": "disable",
        "share": "disabled",
        "snapshots": False,
        "lsp": False,
        "formatter": False,
        "warming": False,
        "automations": False,
        "compaction": {"auto": False, "background": False},
        "policies": [
            {"action": "provider.use", "resource": "*", "effect": "deny"},
            {"action": "provider.use", "resource": "opencode", "effect": "allow"},
            {"action": "tool.use", "resource": "*", "effect": "deny"},
            {"action": "mcp.use", "resource": "*", "effect": "deny"},
            {"action": "skill.use", "resource": "*", "effect": "deny"},
        ],
        "agents": {
            "aiapply-text": {
                "description": "Generate one text response for the AIapply Python pipeline",
                "mode": "primary",
                "steps": 1,
                "system": system + "\nReturn only the requested response. Do not use tools or inspect the filesystem.",
                "permissions": [{"action": "*", "resource": "*", "effect": "deny"}],
                "request": {"body": {"max_tokens": max_tokens}},
            }
        },
    }


def _safe_error(text: str) -> str:
    for name in ("LLM_API_KEY", "OPENCODE_API_KEY", "ANTHROPIC_API_KEY"):
        secret = os.getenv(name)
        if secret:
            text = text.replace(secret, "[REDACTED]")
    return re.sub(r"(?:oc_sk_|sk-ant-)[A-Za-z0-9_-]+", "[REDACTED]", text)[:600]


def parse_response(stdout: str) -> str:
    chunks = []
    finished = False
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except (ValueError, TypeError):
            # CLI notices may be mixed with NDJSON. They are never model text.
            continue
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        if kind == "error":
            error = event.get("error") or {}
            if isinstance(error, dict):
                description = str(error.get("type", "error")) + ": " + str(error.get("message", "Model call failed"))
            else:
                description = str(error)
            raise OpenCodeError("OpenCode error: " + _safe_error(description))
        if kind == "tool_use":
            raise OpenCodeError("OpenCode attempted a tool call; this adapter accepts text only")
        part = event.get("part") or {}
        if not isinstance(part, dict):
            continue
        if kind == "text" and isinstance(part.get("text"), str):
            chunks.append(part["text"])
        elif kind == "step_finish":
            if part.get("reason") != "stop":
                raise OpenCodeError("OpenCode did not finish normally: " + str(part.get("reason")))
            finished = True
    text = "".join(chunks).strip()
    if not text or not finished:
        raise OpenCodeError("OpenCode returned no complete text response (possibly quota or timeout)")
    return text


def _stop(process: subprocess.Popen) -> None:
    """Reap the CLI and its private server on cancellation or timeout."""
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        process.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate()


def chat(system: str, user: str, max_tokens: int, model: str) -> str:
    model_id(model)
    timeout = float(os.getenv("LLM_TIMEOUT", "180"))
    if timeout <= 0 or max_tokens <= 0:
        raise OpenCodeError("LLM_TIMEOUT and max_tokens must be positive")
    binary = executable()
    workspace = RUNTIME / "workspace"
    config_dir = RUNTIME / "config"
    for directory in (workspace, config_dir):
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)

    env = os.environ.copy()
    # Keep this call independent of the user's project and background server.
    env.pop("OPENCODE_CONFIG", None)
    env["OPENCODE_CONFIG_DIR"] = str(config_dir)
    env["OPENCODE_CONFIG_PROJECT_DISABLE"] = "1"
    env["OPENCODE_DISABLE_CLAUDE_CODE"] = "1"
    env["OPENCODE_CONFIG_CONTENT"] = json.dumps(config(system, max_tokens, model))
    if os.getenv("LLM_API_KEY"):
        env["OPENCODE_API_KEY"] = os.environ["LLM_API_KEY"]

    command = [binary, "run", "--standalone", "--format", "json", "--archived", "--title", "AIapply",
               "--agent", "aiapply-text", "--model", model]
    # Prompt travels on stdin, not in a process-list argument or a temporary file.
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True, cwd=workspace,
                               env=env, start_new_session=True)
    try:
        try:
            stdout, stderr = process.communicate(input=user, timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            raise OpenCodeError(f"OpenCode exceeded {timeout:g}s; call stopped without retry") from exc
        if process.returncode:
            # Extract the error envelope without logging prompts or reasoning.
            parse_response(stdout)
            raise OpenCodeError(f"OpenCode exited {process.returncode}: " + _safe_error(stderr))
        return parse_response(stdout)
    finally:
        _stop(process)
