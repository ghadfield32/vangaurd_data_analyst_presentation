with base as (
    select * from {{ ref('stg_advisor_experiment_base') }}
),

quality_findings as (
    select
        'no_email_with_open_dt' as finding_name,
        sum(case when campaign = 2 and opened_email_flag then 1 else 0 end) as finding_value
    from base

    union all

    select
        'no_email_with_click_dt' as finding_name,
        sum(case when campaign = 2 and clicked_email_flag then 1 else 0 end) as finding_value
    from base

    union all

    select
        'pre_experiment_enrollment_count' as finding_name,
        sum(case when pre_experiment_enrollment_flag then 1 else 0 end) as finding_value
    from base
)

select * from quality_findings
