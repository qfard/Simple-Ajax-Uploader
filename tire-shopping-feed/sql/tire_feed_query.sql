-- Template query for generate_feed.py.
-- Adjust table/column names below to match your actual SQL Server schema.
-- The output column aliases (id, title, description, ...) must stay as-is,
-- since generate_feed.py maps rows to Google Shopping feed fields by name.

SELECT
    CAST(p.ProductID AS VARCHAR(50))       AS id,
    p.ProductName                          AS title,
    p.Description                          AS description,
    p.ProductURL                           AS link,
    p.ImageURL                             AS image_link,
    CAST(p.Price AS DECIMAL(10, 2))        AS price,
    p.Currency                             AS currency,
    CASE WHEN p.StockQuantity > 0
         THEN 'in stock'
         ELSE 'out of stock'
    END                                    AS availability,
    p.Brand                                AS brand,
    'new'                                  AS condition,
    p.GTIN                                 AS gtin,
    p.MPN                                  AS mpn,
    p.TireSize                             AS custom_label_0,
    p.Season                               AS custom_label_1
FROM dbo.Tires AS p
WHERE p.IsActive = 1;
