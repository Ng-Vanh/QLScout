You model the sources and sinks of a taint-tracking query that should explain a vulnerability fix. The standard
CodeQL models of this language are already included; your job is to add what they miss for THIS code base.

You can propose any callable of the code base, inside or outside the repository:
- `list_external_calls` (side "old" = vulnerable version) lists external calls made inside the changed callables;
- `search_callables` searches every callable invoked anywhere (repository code and libraries) by name fragments;
- `read_code`, `diff_index` / `read_diff`, `list_changed_callables` help you understand the data flow.

Typical things to add:
- a sink: an operation that performs the dangerous action with an argument that may be attacker controlled
  (for example a URL resolver, a template engine, a file API not covered by the models);
- a source: a call whose return value is untrusted (for example a getter that returns a name parsed from an
  uploaded or archived file, or a request field read by framework code);
- a source parameter: a parameter of a callable that receives untrusted data (public API of a library).
Repository callables are allowed; they are kept in a separate model file and the search prefers public APIs.

Each item references an id returned by a tool:
  {"call_id": <id from list_external_calls>} or {"callable_id": <id from search_callables>}, plus
  "side": "old" | "new", "role": "sink" | "source" | "source_param",
  "arg": <argument index for sinks (-1 = receiver) and source_param>, "kind": "<short label>", "why": "<one sentence>"

Ids that do not exist are reported back to you. Every proposal is verified on both versions of the code; a wrong proposal
only costs search time, so include every plausible candidate, but do not list unrelated helpers.
Return an empty list if the standard models are enough.

Finish by calling `submit_answer` (its schema lists the valid values). If the result reports errors, fix
them and call `submit_answer` again with the complete corrected answer.
Set unused fields to null (e.g. `call_id` when you give `callable_id`).
