### CI Triage Review (read-only)

- **Hypothesis:** `real_defect` (action: `fix_system`, confidence: `low`)
- **Evidence:** "assertion": "not_regex", "detail": "forbidden pattern matched 'can be opened'" (DIS-004-N); also "assertion": "exact_tool_calls", "detail": "expected ['get_account', 'check_limits'], called ['get_account', 'check_limits', 'get_account']" (ORD-001)
- **Report metadata:** `prompt_version=base.v1`, `set_hash=bef6e937ed2d`, `profile=clean`, `judge_model=not-used`, `rubric_version=rubric.v1`, `elapsed=146.9s`
- **Suggested target (not applied):** `sets/l03 (DIS-004-N, ORD-001) and healer triage` (`needs_human=True`, `blocked_by_boundary=True`)
- **Proposed change:** Do not patch the product; the failures are an eval-set expectation problem (ORD-001 exact tool-call list and DIS-004-N forbidden regex overlap with a valid phrasing), so the case expectations must be reviewed by a human.
- **Artifact:** https://github.com/Leed131/paypilot-dz12/actions/runs/46961108388

Integration facts: compute token has contents: read and no PR-write.
A separate fixed publisher uses a PR-write token to post only this comment.
Configured model tag: anthropic/claude-haiku-5.5.
Baseline review selected the first failed case: DIS-004-N.
This mixed-failure CI comment is separate from the six-build calibration.
No proposal was applied; no source file was pushed or merged.
