-- Territory-level performance with data-derived rankings.
-- No hard-coded market share thresholds.

with base as (
    select
        territory,
        channel,
        sum(client)      as total_client,
        sum(opportunity) as total_opportunity,
        count(*)         as row_count
    from {{ ref('stg_transactions') }}
    group by territory, channel
),

ranked as (
    select
        *,
        total_opportunity - total_client as opportunity_gap,
        case
            when total_opportunity > 0
            then total_client / total_opportunity
        end as market_share_pct,
        rank() over (order by (total_opportunity - total_client) desc) as rank_by_gap,
        rank() over (
            order by case when total_opportunity > 0
                          then total_client / total_opportunity
                     end desc nulls last
        ) as rank_by_share
    from base
)

select * from ranked
order by rank_by_gap
