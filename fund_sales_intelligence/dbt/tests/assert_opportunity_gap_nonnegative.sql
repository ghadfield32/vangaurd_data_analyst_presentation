-- opportunity_gap must be >= 0 at the territory grain.
-- A negative gap means client > opportunity (structural invariant violated).

select territory, total_client, total_opportunity, opportunity_gap
from {{ ref('int_territory_rank') }}
where opportunity_gap < -0.01
