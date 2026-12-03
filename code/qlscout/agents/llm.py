from __future__ import annotations

import json
import os
import random
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable


@dataclass
class LLMConfig:
    base_url: str
    model: str
    api_key: str
    timeout: int = 300
    max_tokens: int = 8000
    temperature: float = 0.0
    strict: bool = False  # ask the endpoint to enforce the answer schema (OpenAI; DeepSeek only on its /beta URL)
    max_retries: int = 2  # resubmissions allowed after validation feedback
    reasoning_effort: str = ""  # provider reasoning level, sent only when set
    extra_body: dict | None = None  # merged into every request
    force_tool_choice: bool = False

    @classmethod
    def from_env(cls) -> "LLMConfig":
        return cls(
            base_url=(os.environ.get("LLM_BASE_URL") or "https://api.deepseek.com").rstrip("/"),
            model=os.environ.get("LLM_MODEL") or "deepseek-v4-flash",
            api_key=os.environ.get("LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("OPENAI_API_KEY") or "",
            strict=os.environ.get("LLM_STRICT", "") in ("1", "true", "yes"),
            max_retries=int(os.environ.get("LLM_MAX_RETRIES", "2")),
            max_tokens=int(os.environ.get("LLM_MAX_TOKENS", "8000")),
            reasoning_effort=os.environ.get("LLM_REASONING_EFFORT", ""),
            extra_body=json.loads(os.environ["LLM_EXTRA_BODY"]) if os.environ.get("LLM_EXTRA_BODY") else None,
            force_tool_choice=os.environ.get("LLM_FORCE_TOOL_CHOICE", "") in ("1", "true", "yes"),
        )


def _post(cfg: LLMConfig, payload: dict) -> dict:
    req = urllib.request.Request(f"{cfg.base_url}/chat/completions", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {cfg.api_key}"})
    last = None
    for attempt in range(7):  # rate limits (429) and overload (5xx): exponential backoff with jitter, ~6 min in all
        try:
            with urllib.request.urlopen(req, timeout=cfg.timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")[:500]
            if 400 <= e.code < 500 and e.code != 429:
                raise RuntimeError(f"LLM request rejected (HTTP {e.code}): {body}") from e  # not retryable
            last = f"HTTP {e.code}: {body}"
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
        time.sleep(min(120, 3 * 2 ** attempt) * (0.5 + random.random()))
    raise RuntimeError(f"LLM request failed: {last}")


def extract_json(text: str) -> dict:
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("\n") + 1:] if "\n" in text else text
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < a:
        raise ValueError("no JSON object in the answer")
    return json.loads(text[a:b + 1])


SUBMIT = "submit_answer"


def _history(messages: list) -> list:
    """Messages sent to the endpoint, without the `reasoning_content` of earlier assistant turns: the model sees its
    own tool calls and their results, not its old thinking. Resending it made each turn carry every earlier turn's
    thinking (B10 on Kaggle: 1.57M prompt tokens in 31 turns, mostly old reasoning); DeepSeek accepts tool-call
    histories without it (checked against the API). Applies to every agent alike (QLScout roles and baselines)."""
    return [{k: v for k, v in m.items() if k != "reasoning_content"} if m.get("role") == "assistant" else m
            for m in messages]


def submit_tool(schema: dict, strict: bool = False) -> dict:
    """The final answer is a tool call whose arguments follow `schema` (structured output over tool calling,
    which every OpenAI-compatible endpoint supports; `strict` asks the endpoint to enforce the schema)."""
    t = {"name": SUBMIT, "description": "Submit the final answer. The result says whether it was accepted; if it "
         "lists errors, fix them and call this tool again with the COMPLETE corrected answer.", "parameters": schema}
    if strict:
        t["strict"] = True
    return t


def run_agent(cfg: LLMConfig, system: str, user: str, tools: list[dict], call_tool: Callable[[str, dict], object],
              max_steps: int = 8, transcript: list | None = None, output_schema: dict | None = None,
              validate: Callable[[dict], list] | None = None, max_retries: int = 2, max_tool_chars: int = 12000) -> dict:
    """Tool-calling loop that ends with a structured `submit_answer` call.

    `max_steps` bounds exploration turns (read-only tools); every tool result is cut at `max_tool_chars`. Each submission is checked by `validate`
    (returns a list of error strings); errors go back to the model as the tool result and it may resubmit,
    at most `max_retries` times. Returns the last submission with its remaining errors (empty = valid).
    A plain-text JSON answer is still accepted as a submission (endpoints that ignore tool calling).
    """
    schema = output_schema or {"type": "object"}
    submit = submit_tool(schema, cfg.strict)
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    usage = {"prompt_tokens": 0, "completion_tokens": 0}
    explored, attempts, feedback = 0, 0, []
    last = None

    def check(ans) -> list:
        if not isinstance(ans, dict):
            return ["the answer must be a JSON object"]
        try:
            return list(validate(ans)) if validate else []
        except Exception as e:  # noqa: BLE001 - a validator bug must not kill the agent
            return [f"validator error: {e}"]

    def done(ans, errs, turn) -> dict:
        return {"answer": ans, "errors": errs, "usage": usage, "steps": explored, "turns": turn + 1,
                "attempts": attempts, "feedback": feedback}

    nudged = False
    for turn in range(max_steps + 2 * (max_retries + 1) + 2):
        exploring = explored < max_steps
        if not exploring and not nudged:
            messages.append({"role": "user", "content": f"Tool budget exhausted. Call {SUBMIT} now with your final answer."})
            nudged = True
        payload = {"model": cfg.model, "messages": _history(messages), "temperature": cfg.temperature, "max_tokens": cfg.max_tokens,
                   "tools": [{"type": "function", "function": t} for t in (tools if exploring else []) + [submit]]}
        if cfg.force_tool_choice and not exploring:
            payload["tool_choice"] = "required"
        if cfg.reasoning_effort:
            payload["reasoning_effort"] = cfg.reasoning_effort
        if cfg.extra_body:
            payload.update(cfg.extra_body)
        resp = _post(cfg, payload)
        for k in usage:
            usage[k] += (resp.get("usage") or {}).get(k, 0)
        msg = resp["choices"][0]["message"]
        calls = msg.get("tool_calls") or []
        messages.append({k: v for k, v in msg.items() if k in ("role", "content", "tool_calls", "reasoning_content") and v is not None})
        if transcript is not None:
            transcript.append({"turn": turn, "content": msg.get("content"), "tool_calls": calls})

        if not calls:  # text answer: accept JSON in the content as a submission, otherwise ask for the tool call
            try:
                ans, errs = extract_json(msg.get("content") or ""), None
            except ValueError as e:
                ans, errs = None, [f"no structured answer ({e}); call {SUBMIT}"]
            attempts += 1
            errs = errs if errs is not None else check(ans)
            if ans is not None:
                last = (ans, errs)
            if not errs or attempts > max_retries:
                if last is None:
                    break
                return done(*last, turn)
            feedback.append(errs)
            messages.append({"role": "user", "content": json.dumps({"accepted": False, "errors": errs,
                             "retries_left": max_retries - attempts + 1, "instruction": f"Call {SUBMIT} with the corrected answer."})})
            continue

        if not any(c["function"]["name"] == SUBMIT for c in calls):
            explored += 1
        for c in calls:
            name = c["function"]["name"]
            if name == SUBMIT:
                attempts += 1
                try:
                    ans = json.loads(c["function"].get("arguments") or "{}")
                    errs = check(ans)
                except ValueError as e:
                    ans, errs = None, [f"arguments are not valid JSON: {e}"]
                if ans is not None:
                    last = (ans, errs)
                if transcript is not None:
                    transcript.append({"submit": attempts, "errors": errs})
                if (ans is not None and not errs) or (attempts > max_retries and last is not None):
                    return done(*last, turn)
                if attempts > max_retries:
                    raise RuntimeError(f"agent submitted no parsable answer: {errs}")
                feedback.append(errs)
                out = {"accepted": False, "errors": errs, "retries_left": max_retries - attempts + 1}
            else:
                try:
                    out = call_tool(name, json.loads(c["function"].get("arguments") or "{}"))
                except Exception as e:  # noqa: BLE001 - tool errors are reported to the model
                    out = {"error": str(e)}
            text = json.dumps(out, default=str)
            if len(text) > max_tool_chars:
                text = text[:max_tool_chars] + "...(truncated)"
            messages.append({"role": "tool", "tool_call_id": c["id"], "content": text})
            if transcript is not None:
                transcript.append({"tool": name, "args": c["function"].get("arguments"), "result_chars": len(text)})
    if last is not None:
        return done(*last, turn)
    raise RuntimeError("agent did not submit an answer")
