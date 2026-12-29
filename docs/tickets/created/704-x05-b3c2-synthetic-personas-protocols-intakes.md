# [X05] b3c part 2: protocols, products, intakes, nutrition days and exercise of the synthetic personas
Labels: autodev, data
Milestone: X05 Product walkthrough
Parent: #670

Goal: extend `data/demo/personas.json` and `load_demo` with the records M02-M04 already store, on the timeline of the lab reports from b3c1, so that the demo shows one coherent story for each persona.
Spec refs: x05-product-walkthrough b3c2; requirements "Committed demo dataset", "Demo dataset is loaded into demo users" and "Every feature is shown by coherent demo data"; `docs/DEMO-DATA.md`.
Acceptance: a therapy dose is within the labelled dose of a label that was fetched and is named in the task notes, else the therapy is left out; every record is marked synthetic; the protocol of the clinician-guided persona fits its lab values; `python3 tools/demo/check_dataset.py` exits 0; `load_demo` skips nothing and a second run leaves the same counts; tests for every rule. b3b (staging) follows.
