# [review] Spec-level conflict: raw-by-default publication of lab originals and gVCF versus the project spec's GDPR section and the whitepaper

Labels: review
Parent: #401

Part of #401

Finding `x-privacy-gdpr-F15` of the review of 27 Dec 2026. Severity given by the reviewer: **high**. Not yet verified; to be handled in the defect round after full implementation.

**Severity:** High as a design risk. Nothing of it is built, and the code written so far took the safer path.

**Evidence**
- `openspec/project.md:18-22`: everything public is OpenData, "public genomic data (including the gVCF) and original lab report files are included"; "Raw by default ... no forced obfuscation".
- `openspec/specs/biomarkers-and-labs/spec.md:118-124`: the original report is public by default "exactly as uploaded". `openspec/specs/accounts-and-profiles/spec.md:60` repeats it. `openspec/specs/analytics-and-open-data/spec.md:9-27`: originals and gVCF are in the clonable snapshot.
- The whitepaper puts both behind a gate: "behind a heightened and explicit consent gate, genomic data and original lab reports" (`whitepaper/whitepaper.src.html:316`). The register marks that sentence "covered" by the genomics requirement (`docs/spec-discovery/whitepaper.md:71`), which covers genomic data only (`openspec/specs/genomics/spec.md:25-31`). The mismatch was noticed for another document and left: "the existing spec stands" (Q36, `docs/QUESTIONS.md:105`).
- The code keeps originals private; the default recorded for it is "the original stays private until the user explicitly publishes it" with the question "Should the main spec be changed with a MODIFIED requirement?" (Q62, `docs/QUESTIONS.md:191`). No such requirement was written: the m02 change touches originals only for rollback (`openspec/changes/m02-blood-layer/specs/biomarkers-and-labs/spec.md:111-122`). The roadmap rule is "any deviation updates the spec in the same commit" (`docs/ROADMAP.md:7-9`).
- `openspec/project.md:13-22` lists what supersedes spec v0.3 (the local-first question, Principle 2, Principle 9). It does not mention the GDPR paragraph, which still says "con default privato" (with a private default; `docs/hackingbiology-project-spec.md:264`) and warns that "un protocollo molto peculiare identifica una persona" (a very unusual protocol identifies a person; `:270`).
- Third parties are not considered anywhere: a lab report names the laboratory staff or the requesting physician; a genome exposes relatives. The genomics spec flags the relatives and asks to "confirm it is sufficient" (`openspec/specs/genomics/spec.md:33`); no answer is recorded.
- Other designed surfaces with the same question and no built code: the doctor sheet "as a public link" (`openspec/specs/dashboards-and-doctor-view/spec.md:46-52`; a protected link is specified separately and open, `openspec/changes/s01-spec-discovery/tasks.md:76`); indexable public profile pages (`openspec/changes/s01-spec-discovery/specs/community-and-social/spec.md:51-60`); agent access with "no special genomics carve-out" (`openspec/specs/agent-access/spec.md:24-30`); manager access with permission scopes left open (`openspec/specs/management-and-delegation/spec.md:49`).

**Why it matters**
If the main specs are implemented as written, an original lab PDF with name, date of birth and identifiers becomes public and clonable by default, with redaction off by default. The person's consent cannot cover the third parties named in the file, and a clone cannot be recalled (Q21). The code and the whitepaper already disagree with that text; the text should be brought in line before M12 and the genomics module are built from it.

**Suggested fix**
1. Write the MODIFIED requirement Q62 asks for: originals are private until the owner publishes each one, behind the heightened consent the whitepaper promises, with redaction offered first.
2. Correct the register row `docs/spec-discovery/whitepaper.md:71`.
3. Add to `openspec/project.md` a line on what replaces the GDPR paragraph of spec v0.3, including the rule that publication always follows an act of the user (F1).
4. Add a third-party rule: names of clinicians and laboratories' staff are removed or the file stays private; genomic publication states the effect on relatives and is never the default of a bulk action.
5. Record the answers to Q21 and Q36.

---

Source: docs/audit/2026-12-27/cross/privacy-gdpr.md
