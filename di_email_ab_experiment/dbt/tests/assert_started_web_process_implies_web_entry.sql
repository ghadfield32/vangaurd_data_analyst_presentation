select *
from {{ ref('stg_advisor_experiment_base') }}
where started_web_process_flag
  and not entered_web_experience_flag
