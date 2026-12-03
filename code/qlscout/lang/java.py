from __future__ import annotations

from .base import Adapter, qs

LIB = r"""
/* ---------------- qlscout library (Java) ---------------- */

/** A value-producing call (method call or `new`). */
class QsCall extends Expr {
  QsCall() { this instanceof MethodCall or this instanceof ClassInstanceExpr }
  Callable target() { result = this.(Call).getCallee().getSourceDeclaration() }
  Expr operand() { result = this.(MethodCall).getQualifier() or result = this.(Call).getAnArgument() }
  Expr arg(int i) { result = this.(Call).getArgument(i) }
  predicate isRepo() { this.target().fromSource() }
  /** Operation name: only for callables OUTSIDE the repo (public API, JDK, libraries). */
  string op() { not this.isRepo() and result = this.target().getName() }
}

/** MaD sink of kind k, including its refinements `k[...]` (e.g. path-injection[read]). */
bindingset[k]
predicate qsSinkKind(DataFlow::Node n, string k) { exists(string m | sinkNode(n, m) | m = k or m.matches(k + "[%")) }

predicate qsLt(Expr a, Expr b) { TaintTracking::localExprTaint(a, b) }

/** Local data dependence: local taint, plus every call result depends on its operands. */
predicate qsDep(Expr a, Expr b) { qsLt(a, b) or exists(QsCall c | qsDep(a, c.operand()) and qsLt(c, b)) }

/** Maximum depth of repo-callee inlining in qsParamOp / qsThrows (PF-1a: bounded, no blow-up on deep call graphs). */
int qsInlineDepth() { result = 3 }

/** Operations that repo callable m applies to parameter i, inlining repo callees at most d more levels. */
predicate qsParamOpD(Callable m, int i, string op, int d) {
  d in [0 .. qsInlineDepth()] and m.fromSource() and
  exists(QsCall c |
    c.getEnclosingCallable() = m and qsDep(m.getParameter(i).getAnAccess(), c.operand()) and
    (
      op = c.op()
      or
      d > 0 and exists(int j | c.isRepo() and qsDep(m.getParameter(i).getAnAccess(), c.arg(j)) and qsParamOpD(c.target(), j, op, d - 1))
    )
  )
}

/** Operations that repo callable m applies to parameter i (repo callees inlined up to the depth bound). */
predicate qsParamOp(Callable m, int i, string op) { qsParamOpD(m, i, op, qsInlineDepth() - 1) }

/** Repo callable that may exit by throwing (directly or through repo callees at most d levels down). */
predicate qsThrowsD(Callable m, int d) {
  d in [0 .. qsInlineDepth()] and m.fromSource() and
  (exists(ThrowStmt t | t.getEnclosingCallable() = m) or d > 0 and exists(QsCall c | c.getEnclosingCallable() = m and c.isRepo() and qsThrowsD(c.target(), d - 1)))
}

predicate qsThrows(Callable m) { qsThrowsD(m, qsInlineDepth()) }

predicate qsAssertLike(QsCall c) { not c.isRepo() and c.target().getName() = @@ASSERT_LIKE@@ }

predicate qsCondSite(Expr g) {
  g = any(IfStmt s).getCondition() or g = any(ConditionalExpr e).getCondition() or g = any(LoopStmt l).getCondition()
}

predicate qsCallSite(Expr c) { c.(QsCall).isRepo() and qsThrows(c.(QsCall).target()) or qsAssertLike(c) }

predicate siteMode(Expr s, string mode) { qsCondSite(s) and mode = "cond" or qsCallSite(s) and mode = "call" }

/** Language-neutral pseudo-operation of a comparison (Path 1): never names a repo entity. */
string qsCmpName(BinaryExpr e) {
  e instanceof EqualityTest and e.getAnOperand() instanceof NullLiteral and result = "__cmp_null__"
  or
  e instanceof EqualityTest and not e.getAnOperand() instanceof NullLiteral and result = "__cmp_eq__"
  or
  e instanceof ComparisonExpr and result = "__cmp_rel__"
}

/** Comparison e inside check site s whose operand depends on variable v. */
predicate qsCmpOp(Expr s, Variable v, string op) {
  siteMode(s, _) and
  exists(BinaryExpr e | (e = s or s.getAChildExpr+() = e) and op = qsCmpName(e) and qsDep(v.getAnAccess(), e.getAnOperand()))
}

/** Check site s applies operation op to a value derived from variable v. */
predicate siteOp(Expr s, Variable v, string op) {
  qsCmpOp(s, v, op)
  or
  siteMode(s, _) and
  exists(QsCall c |
    (c = s or s.getAChildExpr+() = c) and qsDep(v.getAnAccess(), c.operand()) and
    (
      op = c.op()
      or
      exists(int j | c.isRepo() and qsDep(v.getAnAccess(), c.arg(j)) and qsParamOp(c.target(), j, op))
    )
  )
}

/** String constants of a check: in the expression, in called repo callables, or in initializers of fields it reads. */
predicate siteConst(Expr s, string k) {
  siteMode(s, _) and
  exists(StringLiteral l | k = l.getValue() |
    s.getAChildExpr*() = l
    or
    exists(QsCall c | (c = s or s.getAChildExpr+() = c) and c.isRepo() and l.getEnclosingCallable() = c.target())
    or
    exists(Field f, FieldAccess fa |
      (s.getAChildExpr*() = fa or exists(QsCall c | (c = s or s.getAChildExpr+() = c) and c.isRepo() and fa.getEnclosingCallable() = c.target())) and
      fa.getField() = f and l.getParent*() = f.getInitializer()
    )
  )
}

/** Use of v controlled by branch b of condition s. */
/** g is s seen through negations; flip = odd number of negations (Guard.controls does not look through `!`). */
predicate qsGuardPart(Expr s, Expr g, boolean flip) {
  qsCondSite(s) and g = s and flip = false
  or
  exists(Expr h, boolean f | qsGuardPart(s, h, f) and g = h.(LogNotExpr).getExpr() and flip = f.booleanNot())
}

predicate qsCondBarrier(Expr s, Variable v, DataFlow::Node n, boolean b) {
  qsCondSite(s) and n.asExpr() = v.getAnAccess() and
  exists(Expr g, boolean flip, boolean c | qsGuardPart(s, g, flip) and g.(Guard).controls(n.asExpr().getBasicBlock(), c) and b = c.booleanXor(flip))
}

/** Use of v dominated by check call s. */
predicate qsCallBarrier(Expr s, Variable v, DataFlow::Node n) {
  qsCallSite(s) and n.asExpr() = v.getAnAccess() and
  dominates(s.getControlFlowNode(), n.asExpr().getControlFlowNode()) and not s.getAChildExpr*() = n.asExpr()
}

/** Result of a (non-repo) transforming operation op. */
predicate qsTransform(DataFlow::Node n, string op) { exists(QsCall c | n.asExpr() = c and c.op() = op) }

/** Operand of a call on an object configured by op (the same object or one derived from it). */
predicate qsConfigured(DataFlow::Node n, string op) {
  exists(QsCall use, MethodCall cfg, Variable o |
    n.asExpr() = use.(Call).getAnArgument() and cfg.(QsCall).op() = op and cfg.getQualifier() = o.getAnAccess() and
    qsDep(o.getAnAccess(), use.(MethodCall).getQualifier())
  )
}

predicate qsT1(DataFlow::Node a, DataFlow::Node b) { TaintTracking::localTaintStep(a, b) or TaintTracking::defaultAdditionalTaintStep(a, b, _) }

/** T2: also propagate through unmodeled library calls (operand -> result). */
predicate qsT2(DataFlow::Node a, DataFlow::Node b) {
  qsT1(a, b) or exists(QsCall c | not c.isRepo() and a.asExpr() = c.operand() and b.asExpr() = c)
}

string qsLoc(DataFlow::Node n) { result = n.getLocation().getFile().getRelativePath() + ":" + n.getLocation().getStartLine() }

/* ---- primitives of the form grammar (knowledge/forms.json); monotone, no dependency on Delta ---- */
string qsCalleeName(QsCall c) { result = qsApiName(c) }

predicate qsArgNode(QsCall c, int i, DataFlow::Node n) { n.asExpr() = c.arg(i) }

predicate qsOperandNode(QsCall c, DataFlow::Node n) { n.asExpr() = c.operand() }

/** Uses of a value passed to call c, controlled by c's result (mode true/false) or dominated by c (mode call). */
predicate qsGuardedByCall(QsCall c, string mode, DataFlow::Node n) {
  exists(Variable v | qsDep(v.getAnAccess(), c.operand()) |
    mode = "true" and exists(Expr s | qsCondSite(s) and s.getAChildExpr*() = c and qsCondBarrier(s, v, n, true))
    or
    mode = "false" and exists(Expr s | qsCondSite(s) and s.getAChildExpr*() = c and qsCondBarrier(s, v, n, false))
    or
    mode = "call" and n.asExpr() = v.getAnAccess() and
    dominates(c.getControlFlowNode(), n.asExpr().getControlFlowNode()) and not c.getAChildExpr*() = n.asExpr()
  )
}

/** Java has no module level: static initializers play that role. */
predicate qsCallAtModuleLevel(QsCall c) { c.getEnclosingCallable() instanceof StaticInitializer }

predicate qsFieldCallArg(DataFlow::Node n, string field) {
  exists(MethodCall use, FieldRead r | r.getField().getName() = field and use.getQualifier() = r and n.asExpr() = use.getAnArgument())
}

predicate qsFieldWrittenIn(string field, string writer) {
  exists(FieldWrite w | w.getField().getName() = field and qsCallableName(w.getEnclosingCallable()) = writer)
}

/** Reads of a field that callable init assigns from its parameter i. */
predicate qsFieldOfParam(DataFlow::Node n, string init, int i) {
  exists(Callable c, FieldWrite w, AssignExpr a, FieldRead r |
    qsCallableName(c) = init and a.getEnclosingCallable() = c and a.getDest() = w and
    qsDep(c.getParameter(i).getAnAccess(), a.getRhs()) and r.getField() = w.getField() and n.asExpr() = r)
}

string qsCallableName(Callable c) {
  result = c.getDeclaringType().getSourceDeclaration().getQualifiedName() + "." + c.getName()
}

/** API name as used by api atoms: `pkg.Type.method`, constructors as `pkg.Type.<init>`. */
string qsApiName(Call c) {
  c instanceof ClassInstanceExpr and
  result = c.getCallee().getDeclaringType().getSourceDeclaration().getQualifiedName() + ".<init>"
  or
  not c instanceof ClassInstanceExpr and result = qsCallableName(c.getCallee().getSourceDeclaration())
}
"""

SINK_APIS = r"""
from DataFlow::Node n, string kid, Call c, int i
where sinkAtom(n, kid) and not qsTestFile(n.getLocation().getFile()) and
  (n.asExpr() = c.getArgument(i) or n.asExpr() = c.(MethodCall).getQualifier() and i = -1)
select kid, qsApiName(c), i, qsLoc(n)
"""

LIB_DELTA = r"""
int qsEndLine(Callable c) { result = max(int l | l = c.getLocation().getEndLine() or l = c.getBody().getLocation().getEndLine()) }

predicate qsDeltaCallable(Callable c) {
  c.fromSource() and
  exists(int l | changedLine(c.getFile().getRelativePath(), l) and l >= c.getLocation().getStartLine() and l <= qsEndLine(c))
}

/** Changed region: callables changed on either side, by qualified name (see deltaName in Delta.qll). */
predicate inDelta(DataFlow::Node n) { deltaName(qsCallableName(n.getEnclosingCallable())) or qsDeltaCallable(n.getEnclosingCallable()) }

predicate qsOnChanged(Expr e) { changedLine(e.getFile().getRelativePath(), e.getLocation().getStartLine()) }

/** Changed unit (dV callable) a node belongs to; the name matches the `delta` facts. */
string qsDeltaUnit(DataFlow::Node n) { inDelta(n) and result = qsCallableName(n.getEnclosingCallable()) }

/** Touch by argument (chi = arg): n is an argument of a call to a changed callable. */
predicate inDeltaArg(DataFlow::Node n) {
  exists(Call c, Callable t | n.asExpr() = c.getAnArgument() and t = c.getCallee().getSourceDeclaration() and
    (qsDeltaCallable(t) or deltaName(qsCallableName(t))))
}
"""

FACTS_LIB = r"""
/* ---- fact extraction only (PF-1a): everything is scoped to callables around dV before any dependence is
   computed, so no relation over all expressions of the repository is materialized. Over the scope, siteOpR and
   siteConstR are equal to siteOp and siteConst (qsLt is intraprocedural, inlining is depth-bounded in both). ---- */

/** dV, direct callers of dV, and constructors of the types that declare dV (field_inits). */
predicate qsRel0(Callable m) {
  m.fromSource() and
  (
    qsDeltaCallable(m)
    or
    exists(Call c | c.getEnclosingCallable() = m and qsDeltaCallable(c.getCallee().getSourceDeclaration()))
    or
    m instanceof Constructor and exists(Callable d | qsDeltaCallable(d) and d.getDeclaringType() = m.getDeclaringType())
  )
}

/** Repo callables reachable from the scope roots in at most d calls (d <= qsInlineDepth()). */
predicate qsRelD(Callable m, int d) {
  qsRel0(m) and d = 0
  or
  exists(Callable p, Call c | qsRelD(p, d - 1) and d in [1 .. qsInlineDepth()] and c.getEnclosingCallable() = p and
    m = c.getCallee().getSourceDeclaration() and m.fromSource())
}

predicate qsRel(Callable m) { qsRelD(m, _) }

/** qsDep from a variable access of a scoped callable. */
predicate qsDepR(Expr a, Expr b) {
  a instanceof VarAccess and qsRel(a.getEnclosingCallable()) and
  (qsLt(a, b) or exists(QsCall c | qsDepR(a, c.operand()) and qsLt(c, b)))
}

predicate qsParamOpR(Callable m, int i, string op, int d) {
  d in [0 .. qsInlineDepth()] and qsRel(m) and
  exists(QsCall c |
    c.getEnclosingCallable() = m and qsDepR(m.getParameter(i).getAnAccess(), c.operand()) and
    (
      op = c.op()
      or
      d > 0 and exists(int j | c.isRepo() and qsDepR(m.getParameter(i).getAnAccess(), c.arg(j)) and qsParamOpR(c.target(), j, op, d - 1))
    )
  )
}

/** Candidate sites of `checks`: check sites on changed lines. */
predicate qsCandChecks(Expr s) { qsOnChanged(s) and not qsTestFile(s.getFile()) and siteMode(s, _) }

/** Candidate sites of `delta_checks`: check sites that call a changed callable. */
predicate qsCandDeltaChecks(Expr s) {
  exists(QsCall c | c.isRepo() and qsDeltaCallable(c.target()) and (c = s or s.getAChildExpr+() = c)) and
  not qsTestFile(s.getFile()) and siteMode(s, _)
}

predicate qsCandSite(Expr s) { qsCandChecks(s) or qsCandDeltaChecks(s) }

predicate siteOpR(Expr s, Variable v, string op) {
  qsCandSite(s) and
  exists(BinaryExpr e | (e = s or s.getAChildExpr+() = e) and op = qsCmpName(e) and qsDepR(v.getAnAccess(), e.getAnOperand()))
  or
  qsCandSite(s) and
  exists(QsCall c |
    (c = s or s.getAChildExpr+() = c) and qsDepR(v.getAnAccess(), c.operand()) and
    (
      op = c.op()
      or
      exists(int j | c.isRepo() and qsDepR(v.getAnAccess(), c.arg(j)) and qsParamOpR(c.target(), j, op, qsInlineDepth() - 1))
    )
  )
}

predicate siteConstR(Expr s, string k) {
  qsCandSite(s) and
  exists(StringLiteral l | k = l.getValue() |
    s.getAChildExpr*() = l
    or
    exists(QsCall c | (c = s or s.getAChildExpr+() = c) and c.isRepo() and l.getEnclosingCallable() = c.target())
    or
    exists(Field f, FieldAccess fa |
      (s.getAChildExpr*() = fa or exists(QsCall c | (c = s or s.getAChildExpr+() = c) and c.isRepo() and fa.getEnclosingCallable() = c.target())) and
      fa.getField() = f and l.getParent*() = f.getInitializer()
    )
  )
}
"""

FACTS = {
    "delta": r"""
from Callable c
where qsDeltaCallable(c)
select qsCallableName(c), c.getFile().getRelativePath(), c.getLocation().getStartLine(), qsEndLine(c)
""",
    "checks": r"""
string siteId(Expr s) { result = s.getFile().getRelativePath() + ":" + s.getLocation().getStartLine() + ":" + s.getLocation().getStartColumn() }

from Expr s, string mode, string kind, string var, string val
where qsCandChecks(s) and siteMode(s, mode) and
  (
    exists(Variable v | siteOpR(s, v, val) and kind = "op" and var = v.getName())
    or
    siteConstR(s, val) and kind = "const" and var = ""
  )
select siteId(s), mode, kind, var, val, qsCallableName(s.getEnclosingCallable())
""",
    "callables": r"""
pragma[noinline]
predicate qsApiCall(Call c, string api) { api = qsApiName(c) }

from string api, string origin, int nargs, int sites
where
  qsApiCall(_, api) and
  sites = count(Call c | qsApiCall(c, api) and not qsTestFile(c.getFile())) and sites > 0 and
  (if exists(Call c | qsApiCall(c, api) and c.getCallee().fromSource()) then origin = "repo" else origin = "external") and
  nargs = max(Call c | qsApiCall(c, api) | c.getNumArgument())
select api, origin, nargs, sites
""",
    "calls": r"""
from QsCall c, int i
where qsDeltaCallable(c.getEnclosingCallable()) and not c.isRepo() and exists(c.arg(i))
select qsApiName(c), i, c.(Call).getNumArgument(), c.getFile().getRelativePath(), c.getLocation().getStartLine(), qsCallableName(c.getEnclosingCallable())
""",
    # ---- frontier facts: neighbourhood of dV, computed once, read by the analyzer
    # check sites at CALLS of changed callables (anywhere): a validator whose body the fix changes
    "delta_checks": r"""
string siteId(Expr s) { result = s.getFile().getRelativePath() + ":" + s.getLocation().getStartLine() + ":" + s.getLocation().getStartColumn() }

from Expr s, string mode, string kind, string var, string val
where qsCandDeltaChecks(s) and siteMode(s, mode) and
  (
    exists(Variable v | siteOpR(s, v, val) and kind = "op" and var = v.getName())
    or
    siteConstR(s, val) and kind = "const" and var = ""
  )
select siteId(s), mode, kind, var, val, qsCallableName(s.getEnclosingCallable())
""",
    "callgraph": r"""
predicate qsNear(Callable a) {
  qsDeltaCallable(a)
  or exists(Call c | c.getEnclosingCallable() = a and qsDeltaCallable(c.getCallee().getSourceDeclaration()))
  or exists(Call c | qsDeltaCallable(c.getEnclosingCallable()) and c.getCallee().getSourceDeclaration() = a)
}

from Callable a, Call c, string origin, int d
where c.getEnclosingCallable() = a and a.fromSource() and qsNear(a) and not qsTestFile(a.getFile()) and
  (if c.getCallee().getSourceDeclaration().fromSource() then origin = "repo" else origin = "external") and
  (if qsDeltaCallable(a) then d = 0 else d = 1)
select qsCallableName(a), qsApiName(c), origin, c.getNumArgument(), d
""",
    "delta_params": r"""
from Callable c, int i
where qsDeltaCallable(c) and exists(c.getParameter(i))
select qsCallableName(c), i, c.getParameter(i).getName()
""",
    "module_calls": r"""
from QsCall c
where qsCallAtModuleLevel(c) and not qsTestFile(c.getFile())
select qsApiName(c), c.getFile().getRelativePath(), c.getLocation().getStartLine()
""",
    "field_writes": r"""
from FieldWrite w
where qsDeltaCallable(w.getEnclosingCallable())
select w.getField().getName(), qsCallableName(w.getEnclosingCallable())
""",
    "field_inits": r"""
/** Constructors of the types that declare a changed callable. */
predicate qsInitCtor(Constructor c) { c.fromSource() and exists(Callable d | qsDeltaCallable(d) and d.getDeclaringType() = c.getDeclaringType()) }

/** Dependence from constructor parameters only (qsDepR would cover the whole scope around dV; on large
    repositories that alone exceeded the Tier II limit). */
predicate qsDepInit(Expr a, Expr b) {
  exists(Constructor c | qsInitCtor(c) and a = c.getAParameter().getAnAccess()) and
  (qsLt(a, b) or exists(QsCall k | qsDepInit(a, k.operand()) and qsLt(k, b)))
}

from Constructor c, int i, FieldWrite w, AssignExpr a
where qsInitCtor(c) and a.getEnclosingCallable() = c and a.getDest() = w and qsDepInit(c.getParameter(i).getAnAccess(), a.getRhs())
select qsCallableName(c), i, w.getField().getName()
""",
}


class JavaAdapter(Adapter):
    name = "java"
    LIB = LIB
    LIB_DELTA = LIB_DELTA
    FLOW = "DataFlow"
    FACT_QUERIES = FACTS
    FACTS_LIB = FACTS_LIB
    SINK_APIS = SINK_APIS
    SITE_T = "Expr"
    VAR_T = "Variable"

    def api_body(self, api: str, arg) -> str:
        head, name = api.rsplit(".", 1)
        pkg, typ = head.rsplit(".", 1)
        decl = f"c.getCallee().getSourceDeclaration().getDeclaringType().getASourceSupertype*().hasQualifiedName({qs(pkg)}, {qs(typ)})"
        callee = "c instanceof ClassInstanceExpr" if name == "<init>" else f"c.getCallee().hasName({qs(name)})"
        if arg == "ret":
            node = "n.asExpr() = c"
        elif int(arg) == -1:
            # receiver: the qualifier of a method call, or of a constructor call (`outer.new Inner()`); a MethodCall cast
            # on a constructor call can never hold and CodeQL rejects the whole query at compile time
            node = ("n.asExpr() = c.(ClassInstanceExpr).getQualifier()" if name == "<init>"
                    else "n.asExpr() = c.(MethodCall).getQualifier()")
        else:
            node = f"n.asExpr() = c.getArgument({int(arg)})"
        return f"exists(Call c | {decl} and {callee} and {node})"

    def callable_body(self, name: str, arg) -> str:
        """Call of a callable identified by its qualified name (repo or library): same encoding as api atoms."""
        return self.api_body(name, arg)

    def param_of_body(self, callable_name: str, arg) -> str:
        head, name = callable_name.rsplit(".", 1)
        pkg, typ = head.rsplit(".", 1) if "." in head else ("", head)
        sel = f"p = c.getParameter({int(arg)})" if arg is not None else "p = c.getAParameter()"
        return (f"exists(Callable c, Parameter p | c.getDeclaringType().hasQualifiedName({qs(pkg)}, {qs(typ)}) and "
                f"c.hasName({qs(name)}) and {sel} and n.asParameter() = p)")

    def db_args(self) -> list[str]:
        return ["--build-mode=none"]
