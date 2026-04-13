select * from {{ source('silver_layer', 'transactions') }}
