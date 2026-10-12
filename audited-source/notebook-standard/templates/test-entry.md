# Test or retest prompt

Config type test; placement S06 and issue links S05; R01/R03–R08/R09/R11/R16. Use when checking a question or repeating a prior test after a change. Preserve failed and inconclusive observations. Instructions/prompts are omitted from publication.


## Identity — required for inclusion

- Your title (`title`): [What is this entry about?]
- Writers (`authors`): [Who wrote these words?]
- Primary issue (`primary_issue`): [Which problem/objective/workstream does this belong to?]
- Work timing (`work_time`): [When did the work happen? Give date/time/range or say unknown; retain uncertainty.]
- Late status (`late_status`): [Was this written later? Say late/on-time/unknown.]

Publisher supplies entry_id, source_revision, submitted_at and original_payload; contributors are optional and distinct from writers.

## Your test — evidence targets (conditional test fields)

- `test_question`: [What were you checking? What would count as success, if defined?]
- `test_configuration`: [Which robot/part/code version? What relevant conditions were held or varied?]
- `test_method`: [How did you run it? What repetitions/measurements did you actually perform?]
- `test_results`: [Record all actual results, including failures. Give units where applicable; distinguish not measured from zero. State what each denominator counts, and identify runs after changes separately from unchanged-state confirmation runs.]
- `body`: [What did you observe? What do you think it means, if you have an interpretation?]

## Evidence and links — conditional

[Attach original data/photo/video and your caption; credit sources. For a retest, link the earlier test with `retests` and the changed configuration with `tests`. Only assert links you can support.]

## Optional

[What was uncertain? Were conditions different? What will you check next?]

Missing conditions or units stay flagged as evidence gaps; an unresolved referenced upload blocks that revision's inclusion. Do not invent extra trials or conclusions; changing-code development runs are not a fixed-version reliability denominator.
