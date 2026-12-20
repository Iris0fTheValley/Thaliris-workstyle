# A handoff that survives a change of agent

Keep one owner for each writable outcome. If the current worker has the context and can finish cheaply, keep it there. Where a second perspective matters, give the reviewer the request and artifact before the first author's explanation.

Pass along the decision and its limits. A useful example follows.

> Restore blank rows after exporting and reopening this CSV. Users depend on the order of empty records. The parser already preserves quoted newlines. A patch that counted physical lines broke that case. You own the exporter. Use the attached fixture and check the reopened CSV in the app. The spreadsheet plugin is outside scope.

Tell the next person what changed, what you observed, and what remains uncertain. A path to a failing fixture is often more useful than a full transcript.

**Research.** When an existing solution might fit, check a primary source against an independent implementation or field report. Compare versions and failure conditions, then try the smallest representative case. Share the finding once. For a local edit with clear requirements, avoid another research round.

**Revising practice.** When a method fails, identify what assumption changed. Change the hint only for the affected context and with the user's agreement. Retest the failed case and a nearby case where the old approach was right.
