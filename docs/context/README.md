# docs/context: working context for picking this project up later

These files let a future session (human or Claude) continue the project without the original conversation.
Read them in this order:

1. **[project_notes.md](project_notes.md)**: current state, decisions, where everything is, how the tooling is set up.
2. **[session_log.md](session_log.md)**: what was done and why, problems hit and their fixes (the traps worth remembering), and the exact commands to rebuild, verify and route.
3. **[../verified_findings.md](../verified_findings.md)**: hardware facts extracted from the OVMS firmware source and the v3.3 schematics.
4. **[../design_review.md](../design_review.md)**: requirement-by-requirement review, deviations from v3.3, and open items before fab.
5. **[../original_brief.md](../original_brief.md)**: the starting brief (historical).

Raw reference material:
- `ovms_v33_mainboard_text.txt`, `ovms_v33_modem_text.txt`: text and coordinates decoded from the official
  OVMS v3.3 schematic PDFs (`vehicle/hardware/v3.3/` in the OVMS repo), as used for the GPIO and wiring checks.
  Format: `x,y<TAB>label` per page (PDF units; Eagle-style y increases downward). Decoded with
  `tools/pdf_text_identity_h.py`.
- `../reports/`: final KiCad ERC and DRC reports for rev A.

Not included on purpose: the SIMCom SIM7600 Hardware Design PDF and any text or crops from it (marked confidential).
Everything the design relies on from it is summarised in `project_notes.md`, `session_log.md` and `design_review.md`.
