-- market_share_pct must be NULL or in [0, 1] across all territory records.
-- A value above 1.0 means client > opportunity, which is a data integrity violation.

select territory, channel, market_share_pct
from {{ ref('int_territory_rank') }}
where market_share_pct > 1.0
