# The job on the halved copy

The whole job, run on data/prescribing/defect: the 2024 extract cut to half, the other two untouched.

What the job printed:

```
task: bronze
task: monitors
FAIL  prescribing_rows_change: -0.47191382196219345
pass  duplicate_prescriber_drug_rows: 0
pass  npi_not_ten_digits: 0
pass  rows_under_the_publication_floor: 0
    raise RuntimeError(f"Stopped by: {', '.join(failed)}")
RuntimeError: Stopped by: prescribing_rows_change
```

Exit code 1. Tables written: bronze_class_payments, bronze_part_d_2023, bronze_part_d_2024.
Result: the job stopped at its monitors task, and no silver or gold table was written.
