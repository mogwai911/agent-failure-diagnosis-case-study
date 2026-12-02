# Historical diagnostic materials

These are the archived English files used by the task-failure-analysis workflow. The four source files were copied without editorial changes. Use [the offline review utility](../diagnostics/README.md) for a portable walkthrough and [the data notes](../docs/diagnostic-data.md) to interpret archived human–judge comparisons.

| Archived source | Published file |
| --- | --- |
| task-failure-analysis/scripts/validate_label.py | [validate_label.py](validate_label.py) |
| task-failure-analysis/references/label_template.json | [label_template.json](label_template.json) |
| task-failure-analysis/references/taxonomy.md | [taxonomy.md](taxonomy.md) |
| task-failure-analysis/references/rubric.md | [rubric.md](rubric.md) |

Run the historical validator on an example label, from the repository root with Python 3.9 or newer:

```sh
python -X utf8 historical/validate_label.py diagnostics/examples/transit-table/reviewer_label.json
```

It checks fields and basic consistency. A passing result does not establish that a human or model selected the correct failure cause. The historical template documents a stricter secondary-label policy than the validator enforces.
