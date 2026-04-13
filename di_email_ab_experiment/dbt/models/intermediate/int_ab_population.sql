select
    *
from {{ ref('stg_advisor_experiment_base') }}
where analysis_population_ab_flag
  and campaign_label in ('Email A', 'Email B')
  and not pre_experiment_enrollment_flag
