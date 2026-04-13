select *
from {{ ref('stg_advisor_experiment_base') }}
where post_experiment_enrollment_flag
  and first_enrollment_dt is null
