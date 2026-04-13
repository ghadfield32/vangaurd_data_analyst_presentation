-- Territory x fund category cross-tab.
-- Answers: which categories are underperforming in which territories?
-- Grain: one row per (territory, channel, category_name) triple.

with base as (

    select
        territory,
        channel,
        category_name,
        sum(client)       as total_client,
        sum(opportunity)  as total_opportunity
    from {{ ref('stg_transactions') }}
    group by territory, channel, category_name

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
            partition by territory
            order by (total_opportunity - total_client) desc
        )                                           as rank_within_territory_by_gap
    from base

)

select *
from with_metrics
order by territory, rank_within_territory_by_gap
