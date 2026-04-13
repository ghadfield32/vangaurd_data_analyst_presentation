select *
from {{ ref('int_ab_population') }}
where campaign_label not in ('Email A', 'Email B')
