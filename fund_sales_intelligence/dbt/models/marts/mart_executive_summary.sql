-- Executive summary: overall totals and channel breakdown.
-- Consumed directly in the 15-20 minute presentation.

with channel_totals as (
    select
        channel,
        sum(client)                           as total_client,
        sum(opportunity)                      as total_opportunity,
        sum(opportunity) - sum(client)        as opportunity_gap,
        case
            when sum(opportunity) > 0
            then sum(client) / sum(opportunity)
        end                                   as market_share_pct,
        count(distinct territory)             as territory_count,
        count(distinct broker_name)           as broker_count,
        count(distinct category_name)         as category_count
    from {{ ref('stg_transactions') }}
    group by channel
),

overall as (
    select
        'Overall'                             as channel,
        sum(client)                           as total_client,
        sum(opportunity)                      as total_opportunity,
        sum(opportunity) - sum(client)        as opportunity_gap,
        case
            when sum(opportunity) > 0
            then sum(client) / sum(opportunity)
        end                                   as market_share_pct,
        count(distinct territory)             as territory_count,
        count(distinct broker_name)           as broker_count,
        count(distinct category_name)         as category_count
    from {{ ref('stg_transactions') }}
)

select * from channel_totals
union all
select * from overall
order by channel
