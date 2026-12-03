from __future__ import annotations

from .. import space as spacemod

GENERIC_TAINT_CLASSES = ["path-traversal", "command-injection", "code-injection", "sql-injection", "xss", "xxe",
                         "unsafe-deserialization", "request-forgery"]


class DefaultPolicy:
    name = "default"

    def analyse(self, ctx) -> dict:
        classes = spacemod.classes_for_cwe(ctx.case.cwe) or list(GENERIC_TAINT_CLASSES)
        return {"classes": classes, "sources": ["remote"], "library_mode": False, "by": self.name}

    def model_calls(self, ctx) -> list:
        return spacemod.learned_atoms(ctx.ad, ctx.classes)

    def propose(self, ctx, R, frontier, mode) -> list:
        return []

    def state(self) -> dict:
        return {}

    def restore(self, st: dict) -> None:
        pass


def make_policy(use_llm: bool, case_dir: str, agent_steps: dict | None = None, roles: str = "all"):
    """`roles`: which roles use the LLM (all | analyst | modeler | proposer, comma separated); the others fall back
    to DefaultPolicy (role ablation L2-L4)."""
    if use_llm and roles != "none":
        from .llm import LLMConfig
        from .roles import LLMPolicy

        cfg = LLMConfig.from_env()
        if cfg.api_key:
            return LLMPolicy(cfg, case_dir, DefaultPolicy(), agent_steps or {}, roles)
    return DefaultPolicy()
