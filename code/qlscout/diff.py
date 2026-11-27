from __future__ import annotations

import re
from dataclasses import dataclass, field

_HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


@dataclass
class FileDelta:
    old_path: str
    new_path: str
    removed: set = field(default_factory=set)  # old-side line numbers
    added: set = field(default_factory=set)  # new-side line numbers
    old_anchor: set = field(default_factory=set)  # old-side positions where lines were inserted
    new_anchor: set = field(default_factory=set)  # new-side positions where lines were deleted

    def lines(self, side: str) -> set:
        return (self.removed | self.old_anchor) if side == "old" else (self.added | self.new_anchor)

    def path(self, side: str) -> str:
        return self.old_path if side == "old" else self.new_path


def parse(diff_text: str) -> list[FileDelta]:
    files: list[FileDelta] = []
    cur = None
    o = n = 0
    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            cur = None
            continue
        if line.startswith("--- "):
            pending_old = line[4:].strip()
            pending_old = pending_old[2:] if pending_old.startswith("a/") else pending_old
            continue
        if line.startswith("+++ "):
            newp = line[4:].strip()
            newp = newp[2:] if newp.startswith("b/") else newp
            oldp = locals().get("pending_old", newp)
            cur = FileDelta(old_path=oldp if oldp != "/dev/null" else "", new_path=newp if newp != "/dev/null" else "")
            files.append(cur)
            continue
        m = _HUNK.match(line)
        if m and cur is not None:
            o, n = int(m.group(1)), int(m.group(3))
            continue
        if cur is None or not line or line.startswith("\\"):
            continue
        c = line[0]
        if c == "-":
            cur.removed.add(o)
            cur.new_anchor.add(max(n - 1, 1))
            o += 1
        elif c == "+":
            cur.added.add(n)
            cur.old_anchor.add(max(o - 1, 1))
            n += 1
        elif c == " ":
            o += 1
            n += 1
    return [f for f in files if f.removed or f.added]


def ql_changed_lines(deltas: list[FileDelta], side: str, names: list[str] | None = None) -> str:
    """Render `Delta.qll` for one side.

    changedLine(file, line): lines changed on this side.
    deltaName(name): callables changed on EITHER side (by qualified name), so that the changed region is the
    same set of callables on both databases; otherwise H3 could hold only because a callable left the region.
    """
    parts = []
    for f in deltas:
        p = f.path(side)
        ls = sorted(f.lines(side))
        if not p or not ls:
            continue
        # merge into contiguous ranges
        ranges = []
        a = b = ls[0]
        for x in ls[1:]:
            if x == b + 1:
                b = x
            else:
                ranges.append((a, b))
                a = b = x
        ranges.append((a, b))
        rs = " or ".join(f"l in [{a} .. {b}]" for a, b in ranges)
        parts.append(f'  f = "{p}" and ({rs})')
    body = "\n  or\n".join(parts) if parts else "  none()"
    nm = " or ".join('n = "' + x.replace('"', '\\"') + '"' for x in sorted(set(names or []))) or "none()"
    return (f"/** Generated: lines changed by the diff ({side} side). */\npredicate changedLine(string f, int l) {{\n{body}\n}}\n\n"
            f"/** Generated: callables changed on either side. */\npredicate deltaName(string n) {{ {nm} }}\n")
