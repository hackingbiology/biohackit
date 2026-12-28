# [review] Rules and uniqueness enforced only in Python

Labels: review
Parent: #401

Part of #401

Finding `x-data-model-F9` of the review of 27 Dec 2026. Severity given by the reviewer: **low**. Not yet verified; to be handled in the defect round after full implementation.

- Severity: low
- Evidence and why it matters: the later modules back their rules with CHECK constraints; the earlier ones rely on `save()` or on the view. Any path that skips them (`update()`, `bulk_create`, a data migration, the shell, a second client of the database) can store rows the application then misreads. One such path is already in use: staging was moved with `dumpdata`/`loaddata` (`openspec/changes/x04-self-contained-runtime/proposal.md:24`), and `loaddata` writes rows without calling any model `save()`.

| Table | Rule held only in Python | Evidence |
|---|---|---|
| `LabReport` | `origin` is `manual` or `import`; an import has a name | `backend/core/models.py:230,269-274` |
| `LabReport` | `original_file`, `original_sha256`, `original_size` are set together | `backend/core/models.py:235-242` |
| `LabResult` | `reported_unit` is not blank | `backend/core/models.py:306`, `backend/core/views.py:245-247` |
| `LabResult` | `validation_state` is one of the five names | `backend/core/models.py:329-333` |
| `LabResult` | `normalised_value` and `normalised_unit` are set together | `backend/core/models.py:315-320` |
| `Biomarker` | `category` and `category_source` are set together; `role` is a known name | `backend/core/models.py:62,66-75,99-103` |
| `GetbasedMarkerMapping` | `kind` is one of the two names (the four constraints pass for any other text) | `backend/core/models.py:592,602-637,642` |
| `Protocol` | `state`, `origin`, `level`, `history` are known names; `title` is not blank; `in_effect_since` is not after `tracked_since` | `backend/protocols/models.py:76-89`, `backend/protocols/omop.py:67` |
| `IntakeEvent`, `TherapySessionEvent` | `state` is one of the four names; an amount only with `done` or `partial`; `occurrence_index` starts at 1 | `backend/protocols/models.py:219-222,428-430`, `backend/protocols/intake.py:70-71` |
| `IntakeConstraint` | the two substances differ; one rule per pair | `backend/protocols/models.py:300-325` |
| `UnitConversion` | `factor` is greater than zero (checked by the seed loader only); the two units differ | `backend/terminology/models.py:71-77`, `backend/terminology/seed_loader.py:95` |
| `SubstanceCode`, review and extraction rows | `system`, `reason`, `status`, `decision` are known names; a resolved review item has a substance and a date; a decision has its date | `backend/substances/models.py:48,139-155,207,219-232` |
| `Substance` | a name appears once; a code of one system belongs to one substance; code strings have no format check (Q116) | `backend/substances/models.py:20,58-60`, `backend/substances/services.py:96-105,120`, `docs/QUESTIONS.md:322` |
| `Profile`, stratified ranges | `sex` is a known letter; height is positive | `backend/accounts/models.py:70-74`, `backend/terminology/models.py:145,168-171` |
| `ProtocolVersion`, `ChangeEvent`, `ActivationAcknowledgment` | rows are never changed or deleted: the guard sits on the default manager and on `save()`/`delete()`; the base manager, cascades and any other client of the database bypass it | `backend/protocols/models.py:15-47` |

- Suggested fix: add the CHECK and unique constraints in one migration per app, each preceded by a query that lists offending rows. For value lists, generate the constraint from the `TextChoices` class, as `backend/protocols/models.py:502-505` already does.

Source: docs/audit/2026-12-27/cross/data-model.md
