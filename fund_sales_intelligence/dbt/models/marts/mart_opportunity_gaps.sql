-- High-priority opportunity gaps from the scoring intermediate model.
-- Ready for direct use in the territory prioritization slide.

select
    broker_name,
    territory,
    channel,
    total_client,
    total_opportunity,
    opportunity_gap,
    market_share_pct,
    gap_quantile_threshold,
    row_number() over (order by opportunity_gap desc) as priority_rank
from {{ ref('int_opportunity_scoring') }}
order by priority_rank
