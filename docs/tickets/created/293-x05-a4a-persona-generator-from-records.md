# [X05] a4 part 1: deterministic persona generator from extracted records

Labels: autodev, feature
Milestone: X05 Product walkthrough
Parent: 

Goal: build the three Q841 personas file-based from the extract_demo records and distributions (`manage.py build_personas`): real series with attribution, gaps by seeded sampling within observed ranges; harden check_dataset.

Spec refs: product-walkthrough (Personas are built deterministically from extracted records; Takedown; Reproducible dataset; Values within observed ranges).

Acceptance: byte-identical output for one seed; sampled values inside min..max; removals leave no trace; three personas; check_dataset never raises on malformed distributions.
