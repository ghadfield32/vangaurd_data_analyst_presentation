-- Broker x fund category cross-tab.
-- Answers: which brokers are strong or weak in which fund categories?
-- Grain: one row per (broker_name, category_name) pair.

with base as (

    select
        broker_name,
        category_name,
        sum(client)       as total_client,
        sum(opportunity)  as total_opportunity
    from {{ ref('stg_transactions') }}
    group by broker_name, category_name

),

with_metrics as (

    select
        *,
        total_opportunity - total_client            as opportunity_gap,
        case
            when total_opportunity > 0
            then total_client / total_opportunity
        end                                         as market_share_pct,
        rank() over (
            partition by broker_name
            order by (total_opportunity - total_client) desc
        )                                           as rank_within_broker_by_gap
    from base

)

select *
from with_metrics
order by broker_name, rank_within_broker_by_gap
