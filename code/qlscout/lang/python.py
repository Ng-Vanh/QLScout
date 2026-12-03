from __future__ import annotations

from .base import Adapter, qs

LIB = r"""
/* ---------------- qlscout library (Python) ---------------- */

predicate qsInSource(AstNode a) { exists(a.getLocation().getFile().getRelativePath()) }

class QsCall extends Call {
  /** Called repo function (resolved by the dataflow dispatch library). */
  Function target() { QsDispatch::resolveCall(this.getAFlowNode(), result, _) and qsInSource(result) }
  Expr operand() { result = this.getFunc().(Attribute).getObject() or result = this.getAnArg() or result = this.getAKeyword().getValue() }
  Expr arg(int i) { result = this.getArg(i) }
  predicate isRepo() { exists(this.target()) }
  /** Operation name: only for calls NOT resolved to a repo function (builtins, stdlib, libraries). */
  string op() { not this.isRepo() and (result = this.getFunc().(Attribute).getName() or result = this.getFunc().(Name).getId()) }
}

predicate qsLt(Expr a, Expr b) { TaintTracking::localTaint(DataFlow::exprNode(a), DataFlow::exprNode(b)) }

/** Local data dependence: local flow/taint, plus every call result depends on its operands. */
predicate qsDep(Expr a, Expr b) { qsLt(a, b) or exists(QsCall c | qsDep(a, c.operand()) and qsLt(c, b)) }

Name qsUse(Variable v) { result.getVariable() = v and result.isUse() }

Name qsParamUse(Function f, int i) { result = qsUse(f.getArg(i).(Name).getVariable()) }

/** Maximum depth of repo-callee inlining in qsParamOp / qsThrows (PF-1a). */
int qsInlineDepth() { result = 3 }

predicate qsParamOpD(Function f, int i, string op, int d) {
  d in [0 .. qsInlineDepth()] and qsInSource(f) and
  exists(QsCall c |
    c.getScope() = f and qsDep(qsParamUse(f, i), c.operand()) and
    (
      op = c.op()
      or
      d > 0 and exists(int j | c.isRepo() and qsDep(qsParamUse(f, i), c.arg(j)) and qsParamOpD(c.target(), j, op, d - 1))
    )
  )
}

predicate qsParamOp(Function f, int i, string op) { qsParamOpD(f, i, op, qsInlineDepth() - 1) }

predicate qsThrowsD(Function f, int d) {
  d in [0 .. qsInlineDepth()] and qsInSource(f) and
  (exists(Raise r | r.getScope() = f) or d > 0 and exists(QsCall c | c.getScope() = f and c.isRepo() and qsThrowsD(c.target(), d - 1)))
}

predicate qsThrows(Function f) { qsThrowsD(f, qsInlineDepth()) }

predicate qsCondSite(Expr g) { g = any(If s).getTest() or g = any(IfExp e).getTest() or g = any(While w).getTest() }

predicate qsCallSite(Expr c) { c.(QsCall).isRepo() and qsThrows(c.(QsCall).target()) or c = any(Assert a).getTest() }

predicate siteMode(Expr s, string mode) { qsCondSite(s) and mode = "cond" or qsCallSite(s) and mode = "call" }

/** Language-neutral pseudo-operation of a comparison (Path 1): never names a repo entity. */
string qsCmpName(Compare e) {
  exists(Cmpop o | o = e.getAnOp() |
    (o instanceof Is or o instanceof IsNot) and (e.getLeft() instanceof None or e.getAComparator() instanceof None) and result = "__cmp_null__"
    or
    (o instanceof Eq or o instanceof NotEq or o instanceof Is or o instanceof IsNot) and
      not (e.getLeft() instanceof None or e.getAComparator() instanceof None) and result = "__cmp_eq__"
    or
    (o instanceof Eq or o instanceof NotEq) and (e.getLeft() instanceof None or e.getAComparator() instanceof None) and result = "__cmp_null__"
    or
    (o instanceof Lt or o instanceof LtE or o instanceof Gt or o instanceof GtE) and result = "__cmp_rel__"
    or
    (o instanceof In or o instanceof NotIn) and result = "__cmp_in__"
  )
}

Expr qsCmpOperand(Compare e) { result = e.getLeft() or result = e.getAComparator() }

predicate qsCmpOp(Expr s, Variable v, string op) {
  siteMode(s, _) and
  exists(Compare e | (e = s or s.getAChildNode+() = e) and op = qsCmpName(e) and qsDep(qsUse(v), qsCmpOperand(e)))
}

predicate siteOp(Expr s, Variable v, string op) {
  qsCmpOp(s, v, op)
  or
  siteMode(s, _) and
  exists(QsCall c |
    (c = s or s.getAChildNode+() = c) and qsDep(qsUse(v), c.operand()) and
    (
      op = c.op()
      or
      exists(int j | c.isRepo() and qsDep(qsUse(v), c.arg(j)) and qsParamOp(c.target(), j, op))
    )
  )
}

predicate siteConst(Expr s, string k) {
  siteMode(s, _) and
  exists(StringLiteral l | k = l.getText() |
    s.getAChildNode*() = l
    or
    exists(QsCall c | (c = s or s.getAChildNode+() = c) and c.isRepo() and l.getScope() = c.target())
  )
}

predicate qsCondBarrier(Expr s, Variable v, DataFlow::Node n, boolean b) {
  qsCondSite(s) and n.asExpr() = qsUse(v) and
  exists(ConditionBlock cb | cb.getLastNode().getNode() = s.getAChildNode*() and cb.controls(n.asCfgNode().getBasicBlock(), b))
}

predicate qsCallBarrier(Expr s, Variable v, DataFlow::Node n) {
  qsCallSite(s) and n.asExpr() = qsUse(v) and s.getAFlowNode().strictlyDominates(n.asCfgNode())
}

predicate qsTransform(DataFlow::Node n, string op) { exists(QsCall c | n.asExpr() = c and c.op() = op) }

/** Operand of a call on an object configured by op, or of a call passing keyword argument op. */
predicate qsConfigured(DataFlow::Node n, string op) {
  exists(QsCall use | n.asExpr() = use.operand() |
    use.getAKeyword().getArg() = op
    or
    exists(QsCall cfg, Variable o |
      cfg.op() = op and cfg.getFunc().(Attribute).getObject() = qsUse(o) and qsDep(qsUse(o), use.getFunc().(Attribute).getObject())
    )
  )
}

predicate qsT1(DataFlow::Node a, DataFlow::Node b) { none() }

predicate qsT2(DataFlow::Node a, DataFlow::Node b) {
  exists(QsCall c | not c.isRepo() and a.asExpr() = c.operand() and b.asExpr() = c)
}

/** Dotted API name (`os.path.join`, `requests.Session().get`) of an API graph node, depth-bounded. */
string qsDotted(API::Node a, int d) {
  d = 0 and exists(string m | a = API::moduleImport(m) and result = m)
  or
  d in [1 .. 6] and exists(API::Node p, string x | a = p.getMember(x) and result = qsDotted(p, d - 1) + "." + x)
  or
  d in [1 .. 6] and exists(API::Node p | a = p.getReturn() and result = qsDotted(p, d - 1) + "()")
}

string qsApiName(QsCall c) {
  result = min(string s | exists(API::Node a, int d | a.getACall().asExpr() = c and s = qsDotted(a, d)) | s)
}

string qsLoc(DataFlow::Node n) { result = n.getLocation().getFile().getRelativePath() + ":" + n.getLocation().getStartLine() }

/* ---- primitives of the form grammar (knowledge/forms.json); monotone, no dependency on Delta ---- */
string qsCalleeName(QsCall c) { result = qsScopeName(c.target()) or not c.isRepo() and result = qsApiName(c) }

predicate qsArgNode(QsCall c, int i, DataFlow::Node n) { n.asExpr() = c.arg(i) }

predicate qsOperandNode(QsCall c, DataFlow::Node n) { n.asExpr() = c.operand() }

/** Uses of a value passed to call c, controlled by c's result (mode true/false) or dominated by c (mode call). */
predicate qsGuardedByCall(QsCall c, string mode, DataFlow::Node n) {
  exists(Variable v | qsDep(qsUse(v), c.operand()) |
    mode = "true" and exists(Expr s | qsCondSite(s) and s.getAChildNode*() = c and qsCondBarrier(s, v, n, true))
    or
    mode = "false" and exists(Expr s | qsCondSite(s) and s.getAChildNode*() = c and qsCondBarrier(s, v, n, false))
    or
    mode = "call" and n.asExpr() = qsUse(v) and c.getAFlowNode().strictlyDominates(n.asCfgNode())
  )
}

predicate qsCallAtModuleLevel(QsCall c) { c.getScope() instanceof Module }

predicate qsFieldCallArg(DataFlow::Node n, string field) {
  exists(QsCall use | use.getFunc().(Attribute).getName() = field and
    (n.asExpr() = use.getAnArg() or n.asExpr() = use.getAKeyword().getValue()))
}

predicate qsFieldWrittenIn(string field, string writer) {
  exists(Attribute w | w.getName() = field and w.getCtx() instanceof Store and qsScopeName(w.getScope()) = writer)
}

/** Reads of `self.x` in the methods of a class whose function init assigns `self.x` from its parameter i. */
predicate qsFieldOfParam(DataFlow::Node n, string init, int i) {
  exists(Function f, Attribute w, Attribute r, AssignStmt s |
    qsScopeName(f) = init and s.getScope() = f and s.getATarget() = w and
    w.getObject().(Name).getId() = "self" and qsDep(qsParamUse(f, i), s.getValue()) and
    r.getObject().(Name).getId() = "self" and r.getName() = w.getName() and r.getCtx() instanceof Load and
    r.getScope().getEnclosingScope() = f.getEnclosingScope() and n.asExpr() = r)
}

string qsScopeName(Scope s) {
  result = s.getLocation().getFile().getRelativePath().regexpReplaceAll("\\.py$", "").replaceAll("/", ".") + "." + s.(Function).getQualifiedName()
  or s instanceof Class and result = s.getLocation().getFile().getRelativePath().regexpReplaceAll("\\.py$", "").replaceAll("/", ".") + "." + s.(Class).getQualifiedName()
  or s instanceof Module and result = s.getLocation().getFile().getRelativePath()
}
"""

LIB_DELTA = r"""
int qsEndLine(Scope f) { result = max(AstNode a | a.getScope() = f | a.getLocation().getEndLine()) }

predicate qsDeltaFunction(Function f) {
  qsInSource(f) and
  exists(int l | changedLine(f.getLocation().getFile().getRelativePath(), l) and l >= f.getLocation().getStartLine() and l <= qsEndLine(f))
}

/** Changed unit: a changed function, or a module/class body with a statement on a changed line (top-level code). */
predicate qsDeltaScope(Scope s) {
  qsDeltaFunction(s)
  or
  not s instanceof Function and
  exists(AstNode a | a.getScope() = s and qsInSource(a) and
    changedLine(a.getLocation().getFile().getRelativePath(), a.getLocation().getStartLine()))
}

/** Node inside a changed function (innermost), or at module level on a changed line. */
predicate inDelta(DataFlow::Node n) {
  deltaName(qsScopeName(n.getScope()))
  or
  exists(Function f | f = n.getScope().getEnclosingScope*() and qsDeltaFunction(f) and
    not exists(Function g | g = n.getScope().getEnclosingScope*() and g.getEnclosingScope+() = f))
  or
  n.getScope() instanceof Module and changedLine(n.getLocation().getFile().getRelativePath(), n.getLocation().getStartLine())
}

predicate qsOnChanged(Expr e) { changedLine(e.getLocation().getFile().getRelativePath(), e.getLocation().getStartLine()) }

/** Changed unit (innermost changed scope) a node belongs to; the name matches the `delta` facts. */
string qsDeltaUnit(DataFlow::Node n) {
  inDelta(n) and
  (
    exists(Scope s | s = n.getScope().getEnclosingScope*() and qsDeltaScope(s) and
      not exists(Scope g | g = n.getScope().getEnclosingScope*() and qsDeltaScope(g) and g.getEnclosingScope+() = s) and
      result = qsScopeName(s))
    or
    deltaName(qsScopeName(n.getScope())) and result = qsScopeName(n.getScope())
  )
}

/** Touch by argument (chi = arg): n is an argument of a call to a changed function. */
predicate inDeltaArg(DataFlow::Node n) {
  exists(QsCall c | (n.asExpr() = c.getAnArg() or n.asExpr() = c.getAKeyword().getValue()) and
    (qsDeltaScope(c.target()) or deltaName(qsScopeName(c.target()))))
}
"""

FACTS_LIB = r"""
/* ---- fact extraction only (PF-1a): scoped to functions around dV before any dependence is computed; over the
   scope, siteOpR / siteConstR equal siteOp / siteConst. ---- */

/** dV, direct callers of dV, and __init__ of the classes that declare dV (field_inits). */
predicate qsRel0(Function f) {
  qsInSource(f) and
  (
    qsDeltaFunction(f)
    or
    exists(QsCall c | c.getScope() = f and qsDeltaFunction(c.target()))
    or
    f.getName() = "__init__" and exists(Function g | qsDeltaFunction(g) and g.getEnclosingScope() = f.getEnclosingScope() and f.getEnclosingScope() instanceof Class)
  )
}

predicate qsRelD(Function f, int d) {
  qsRel0(f) and d = 0
  or
  exists(Function p, QsCall c | qsRelD(p, d - 1) and d in [1 .. qsInlineDepth()] and c.getScope() = p and f = c.target())
}

predicate qsRel(Function f) { qsRelD(f, _) }

/** Module-level code on changed lines has no enclosing function: it is in scope too. */
predicate qsRelScope(Scope s) { qsRel(s) or s instanceof Module and exists(AstNode a | a.getScope() = s and qsOnChanged(a)) }

predicate qsDepR(Expr a, Expr b) {
  a instanceof Name and qsRelScope(a.getScope()) and
  (qsLt(a, b) or exists(QsCall c | qsDepR(a, c.operand()) and qsLt(c, b)))
}

predicate qsParamOpR(Function f, int i, string op, int d) {
  d in [0 .. qsInlineDepth()] and qsRel(f) and
  exists(QsCall c |
    c.getScope() = f and qsDepR(qsParamUse(f, i), c.operand()) and
    (
      op = c.op()
      or
      d > 0 and exists(int j | c.isRepo() and qsDepR(qsParamUse(f, i), c.arg(j)) and qsParamOpR(c.target(), j, op, d - 1))
    )
  )
}

predicate qsCandChecks(Expr s) { qsOnChanged(s) and not qsTestFile(s.getLocation().getFile()) and siteMode(s, _) }

predicate qsCandDeltaChecks(Expr s) {
  exists(QsCall c | qsDeltaFunction(c.target()) and (c = s or s.getAChildNode+() = c)) and
  not qsTestFile(s.getLocation().getFile()) and siteMode(s, _)
}

predicate qsCandSite(Expr s) { qsCandChecks(s) or qsCandDeltaChecks(s) }

predicate siteOpR(Expr s, Variable v, string op) {
  qsCandSite(s) and
  exists(Compare e | (e = s or s.getAChildNode+() = e) and op = qsCmpName(e) and qsDepR(qsUse(v), qsCmpOperand(e)))
  or
  qsCandSite(s) and
  exists(QsCall c |
    (c = s or s.getAChildNode+() = c) and qsDepR(qsUse(v), c.operand()) and
    (
      op = c.op()
      or
      exists(int j | c.isRepo() and qsDepR(qsUse(v), c.arg(j)) and qsParamOpR(c.target(), j, op, qsInlineDepth() - 1))
    )
  )
}

predicate siteConstR(Expr s, string k) {
  qsCandSite(s) and
  exists(StringLiteral l | k = l.getText() |
    s.getAChildNode*() = l
    or
    exists(QsCall c | (c = s or s.getAChildNode+() = c) and c.isRepo() and l.getScope() = c.target())
  )
}
"""

FACTS = {
    "delta": r"""
from Scope f
where qsDeltaScope(f)
select qsScopeName(f), f.getLocation().getFile().getRelativePath(), f.getLocation().getStartLine(), qsEndLine(f)
""",
    "checks": r"""
string siteId(Expr s) { result = s.getLocation().getFile().getRelativePath() + ":" + s.getLocation().getStartLine() + ":" + s.getLocation().getStartColumn() }

from Expr s, string mode, string kind, string var, string val
where qsCandChecks(s) and siteMode(s, mode) and
  (
    exists(Variable v | siteOpR(s, v, val) and kind = "op" and var = v.getId())
    or
    siteConstR(s, val) and kind = "const" and var = ""
  )
select siteId(s), mode, kind, var, val, qsScopeName(s.getScope())
""",
    "callables": r"""
string calleeName(QsCall c) { result = qsScopeName(c.target()) or not c.isRepo() and result = qsApiName(c) }

pragma[noinline]
predicate qsApiCall(QsCall c, string api) { api = calleeName(c) }

from string api, string origin, int nargs, int sites
where
  qsApiCall(_, api) and
  sites = count(QsCall c | qsApiCall(c, api) and not qsTestFile(c.getLocation().getFile())) and sites > 0 and
  (if exists(QsCall c | qsApiCall(c, api) and c.isRepo()) then origin = "repo" else origin = "external") and
  nargs = max(QsCall c | qsApiCall(c, api) | count(c.getAnArg()))
select api, origin, nargs, sites
""",
    "calls": r"""
string apiName(QsCall c) { result = qsApiName(c) or not exists(qsApiName(c)) and result = "?." + c.op() }

from QsCall c, int i
where qsDeltaScope(c.getScope()) and (c.getScope() instanceof Function or qsOnChanged(c)) and not c.isRepo() and exists(c.arg(i))
select apiName(c), i, count(c.getAnArg()), c.getLocation().getFile().getRelativePath(), c.getLocation().getStartLine(), qsScopeName(c.getScope())
""",
    # ---- frontier facts: neighbourhood of dV, computed once, read by the analyzer
    # check sites at CALLS of changed functions (anywhere): a validator whose body the fix changes
    "delta_checks": r"""
string siteId(Expr s) { result = s.getLocation().getFile().getRelativePath() + ":" + s.getLocation().getStartLine() + ":" + s.getLocation().getStartColumn() }

from Expr s, string mode, string kind, string var, string val
where qsCandDeltaChecks(s) and siteMode(s, mode) and
  (
    exists(Variable v | siteOpR(s, v, val) and kind = "op" and var = v.getId())
    or
    siteConstR(s, val) and kind = "const" and var = ""
  )
select siteId(s), mode, kind, var, val, qsScopeName(s.getScope())
""",
    "callgraph": r"""
predicate qsNear(Function a) {
  qsDeltaFunction(a)
  or exists(QsCall c | c.getScope() = a and qsDeltaFunction(c.target()))
  or exists(QsCall c | qsDeltaFunction(c.getScope()) and c.target() = a)
}

from Function a, QsCall c, string origin, int d
where c.getScope() = a and qsNear(a) and not qsTestFile(a.getLocation().getFile()) and exists(qsCalleeName(c)) and
  (if c.isRepo() then origin = "repo" else origin = "external") and
  (if qsDeltaFunction(a) then d = 0 else d = 1)
select qsScopeName(a), qsCalleeName(c), origin, count(c.getAnArg()), d
""",
    "delta_params": r"""
from Function f, int i
where qsDeltaFunction(f) and exists(f.getArg(i))
select qsScopeName(f), i, f.getArg(i).(Name).getId()
""",
    "module_calls": r"""
from QsCall c
where qsCallAtModuleLevel(c) and not qsTestFile(c.getLocation().getFile()) and exists(qsCalleeName(c))
select qsCalleeName(c), c.getLocation().getFile().getRelativePath(), c.getLocation().getStartLine()
""",
    "field_writes": r"""
from Attribute w
where w.getCtx() instanceof Store and qsDeltaScope(w.getScope())
select w.getName(), qsScopeName(w.getScope())
""",
    "field_inits": r"""
/** __init__ of the classes that declare a changed function. */
predicate qsInitFn(Function f) {
  f.getName() = "__init__" and f.getEnclosingScope() instanceof Class and
  exists(Function g | qsDeltaFunction(g) and g.getEnclosingScope() = f.getEnclosingScope())
}

/** Dependence from __init__ parameters only (cheaper than qsDepR over the whole scope around dV). */
predicate qsDepInit(Expr a, Expr b) {
  exists(Function f, int i | qsInitFn(f) and a = qsParamUse(f, i)) and
  (qsLt(a, b) or exists(QsCall k | qsDepInit(a, k.operand()) and qsLt(k, b)))
}

from Function f, int i, Attribute w, AssignStmt s
where qsInitFn(f) and s.getScope() = f and s.getATarget() = w and w.getObject().(Name).getId() = "self" and
  qsDepInit(qsParamUse(f, i), s.getValue())
select qsScopeName(f), i, w.getName()
""",
}


SINK_APIS = r"""
from DataFlow::Node n, string kid, QsCall c, int i
where sinkAtom(n, kid) and not qsTestFile(n.getLocation().getFile()) and n.asExpr() = c.getArg(i)
select kid, qsApiName(c), i, qsLoc(n)
"""


class PythonAdapter(Adapter):
    name = "python"
    LIB = LIB
    LIB_DELTA = LIB_DELTA
    FLOW = "TaintTracking"
    FACT_QUERIES = FACTS
    FACTS_LIB = FACTS_LIB
    SINK_APIS = SINK_APIS
    SITE_T = "Expr"
    VAR_T = "Variable"

    def api_body(self, api: str, arg) -> str:
        """api: dotted path (`os.path.join`); `X()` denotes the return value of X (`requests.Session().get`)."""
        segs = api.split(".")
        expr = f"API::moduleImport({qs(segs[0].removesuffix('()'))})"
        if segs[0].endswith("()"):
            expr += ".getReturn()"
        for s in segs[1:]:
            expr += f".getMember({qs(s.removesuffix('()'))})"
            if s.endswith("()"):
                expr += ".getReturn()"
        if arg == "ret":
            return f"n = {expr}.getACall()"
        if isinstance(arg, str) and arg.startswith("kw:"):
            return f"n = {expr}.getACall().getArgByName({qs(arg[3:])})"
        return f"n = {expr}.getACall().getArg({int(arg)})"

    def callable_body(self, name: str, arg) -> str:
        """Call of a repo function identified by qsScopeName (repo functions are not reachable through API graphs)."""
        if arg == "ret":
            node = "n.asExpr() = c"
        elif isinstance(arg, str) and arg.startswith("kw:"):
            node = f"n.asExpr() = c.getAKeyword().getValue() and c.getAKeyword().getArg() = {qs(arg[3:])}"
        else:
            node = f"n.asExpr() = c.getArg({int(arg)})"
        return f"exists(QsCall c | qsScopeName(c.target()) = {qs(name)} and {node})"

    def param_of_body(self, callable_name: str, arg) -> str:
        sel = f"f.getArg({int(arg)})" if arg is not None else "f.getAnArg()"
        return f"exists(Function f | qsScopeName(f) = {qs(callable_name)} and n.(DataFlow::ParameterNode).getParameter() = {sel})"

    LEVELS = {"T0": "default taint steps of the Python library (TaintTracking)",
              "T1": "T0 + implicit reads of attributes/containers at sinks (no extra step: field flow across methods "
                    "is modeled by the source form field_of, not by T)",
              "T2": "T1 + propagation through calls of unmodeled library functions (operand -> result)"}

    def db_args(self) -> list[str]:
        return []
