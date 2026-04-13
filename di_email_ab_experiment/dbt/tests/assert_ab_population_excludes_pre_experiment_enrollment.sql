select *
from {{ ref('int_ab_population') }}
where pre_experiment_enrollment_flag
