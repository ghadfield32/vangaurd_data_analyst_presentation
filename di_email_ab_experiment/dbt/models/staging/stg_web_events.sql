with source_data as (
    select * from {{ source('silver_layer', 'web_events') }}
)

select *
from source_data
