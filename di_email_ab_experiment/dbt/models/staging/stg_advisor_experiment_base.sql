with source_data as (
    select * from {{ source('silver_layer', 'advisor_experiment_base') }}
)

select *
from source_data
