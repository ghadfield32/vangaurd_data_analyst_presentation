-- Opportunity scoring by broker + territory combination.
-- Identifies where total market is large and Firm X has zero or low share.
-- Threshold is data-derived (90th percentile of opportunity_gap).

with base as (
    select
        broker_name,
        territory,
        channel,
        sum(client)      as total_client,
        sum(opportunity) as total_opportunity,
        count(*)         as row_count
    from {{ ref('stg_transactions') }}
    group by broker_name, territory, channel
),

with_gap as (
    select
        *,
        total_opportunity - total_client as opportunity_gap,
        case
            when total_opportunity > 0
            then total_client / total_opportunity
        end as market_share_pct
    from base
),

gap_threshold as (
    select percentile_cont(0.9) within group (order by opportunity_gap) as p90_gap
    from with_gap
),

scored as (
    select
        w.*,
        g.p90_gap as gap_quantile_threshold,
        opportunity_gap >= g.p90_gap as is_high_gap,
        total_client = 0             as is_zero_client
    from with_gap w
    cross join gap_threshold g
)

select *
from scored
where is_high_gap and is_zero_client
order by opportunity_gap desc
