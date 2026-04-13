with base as (
    select * from {{ ref('stg_advisor_experiment_base') }}
),

metrics as (
    select
        campaign_label,
        count(*) as population_count,
        sum(case when opened_email_flag then 1 else 0 end) as opened_email_count,
        sum(case when clicked_email_flag then 1 else 0 end) as clicked_email_count,
        sum(case when entered_web_experience_flag then 1 else 0 end) as entered_web_experience_count,
        sum(case when started_web_process_flag then 1 else 0 end) as started_web_process_count,
        sum(case when post_experiment_enrollment_flag then 1 else 0 end) as post_experiment_enrollment_count
    from base
    group by 1
)

select
    campaign_label,
    population_count,
    opened_email_count,
    clicked_email_count,
    entered_web_experience_count,
    started_web_process_count,
    post_experiment_enrollment_count,
    opened_email_count * 1.0 / nullif(population_count, 0) as opened_email_rate,
    clicked_email_count * 1.0 / nullif(population_count, 0) as clicked_email_rate,
    entered_web_experience_count * 1.0 / nullif(population_count, 0) as entered_web_experience_rate,
    started_web_process_count * 1.0 / nullif(population_count, 0) as started_web_process_rate,
    post_experiment_enrollment_count * 1.0 / nullif(population_count, 0) as post_experiment_enrollment_rate
from metrics
