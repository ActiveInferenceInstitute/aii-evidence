# Worked case for index evidence change impact

A weak result supplies a comparison, and the comparison supplies a figure. A guide cites the weak result as context and covers a separate method.

Adding a contextual citation leaves the guide outside the affected set. Misclassifying that citation as a necessary dependency spuriously flags it.

```pycon
>>> def affected(edges, changed):
...     seen = set(changed)
...     pending = list(changed)
...     while pending:
...         source = pending.pop()
...         for upstream, downstream, kind in edges:
...             if upstream == source and kind == "required" and downstream not in seen:
...                 seen.add(downstream)
...                 pending.append(downstream)
...     return sorted(seen)
>>> dependencies = [("weak", "comparison", "required"), ("comparison", "figure", "required")]
>>> contextual = ("weak", "guide", "citation")
>>> affected([*dependencies, contextual], ["weak"])
['comparison', 'figure', 'weak']
>>> affected([*dependencies, ("weak", "guide", "required")], ["weak"])
['comparison', 'figure', 'guide', 'weak']

```

This is an original, synthetic exercise. The [pinned public entry point](https://github.com/ActiveInferenceInstitute/aii-evidence/blob/06f6617c8aff1a2fbf625a419daf0e8dd2398edb/README.md) supplies project context for the method. Execute a native path separately if a claim depends on that path.
