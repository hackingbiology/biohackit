# [review] Residual medium findings on x04-b1b-ci-and-gates-on-sqlite

Labels: autodev

[
 {
  "file": "backend/substances/products.py",
  "line": 42,
  "severity": "medium",
  "claim": "Product ingredient amount_per_unit is not guarded by stored_exactly, so on SQLite a value of more than 15 significant digits that fits the column is stored rounded. This contradicts Q843.",
  "fix": "In _amount, raise SubstanceError({\"amount_per_unit\": ...}) when not stored_exactly(value). Add a test with a 16+ digit value that fits the column.",
  "confirmed": true,
  "reason": "products.py:42 returns Decimal(raw.strip()) after only the regex check. PLAIN_AMOUNT allows 18 integer and 12 decimal digits. A grep for stored_exactly outside tests finds only intake.py, therapy.py and core/models.py, so substances/ has no guard. Q843 says nothing is ever stored rounded, which this path breaks."
 },
 {
  "file": "docs/QUESTIONS.md",
  "line": 584,
  "severity": "medium",
  "claim": "Q843 wrongly says production runs PostgreSQL, so the other DecimalFields (normalised_value, UnitConversion.factor, ReferenceRange low/high) are judged harmless although they are rounded on the SQLite default.",
  "fix": "Correct Q843 to say SQLite is the default runtime. Either guard the other DecimalField write paths or record their rounding as an open question.",
  "confirmed": true,
  "reason": "Q843 at line 584 says 'production runs PostgreSQL (values are rounded only on SQLite, never in production)' and lists only the lab, therapy and intake paths. That conflicts with the SQLite-default decision in the task (Q726). I did not open the model files, so I did not re-check the unguarded columns. The wording of the premise is a real documentation defect."
 },
 {
  "file": "backend/tests/test_lab_unit_conversion_view.py",
  "line": 189,
  "severity": "medium",
  "claim": "The exact-conversion test builds its expected value from the factor read back from the database, so it cannot detect a factor that was rounded on storage.",
  "fix": "Compute expected from the literal factor. Alternatively, guard UnitConversion writes, or use a factor of 15 digits or fewer.",
  "confirmed": true,
  "reason": "Lines 186-191 read stored_factor = UnitConversion.objects.get().factor. The comment says the factor is 'rounded on SQLite'. The written factor has 30 significant digits, and the expected value is derived from the stored value, so the assertion passes against a rounded number."
 }
]
