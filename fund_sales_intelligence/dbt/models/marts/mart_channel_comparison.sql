-- Channel comparison (IBD vs. Wirehouse) with territory-level detail.
-- Supports the channel analysis slide in the presentation.

select
    channel,
    territory,
    total_client,
    total_opportunity,
    opportunity_gap,
    market_share_pct,
    rank_by_gap,
    rank_by_share,
    row_count
from {{ ref('int_territory_rank') }}
order by channel, rank_by_gap
