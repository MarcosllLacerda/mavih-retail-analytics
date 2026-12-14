-- Geolocation is an observation dataset. The aggregate avoids spreading one order across many coordinates.
CREATE TABLE gold.dim_postal_area AS
SELECT geolocation_zip_code_prefix AS zip_code_prefix, geolocation_state AS state,
       count(*) AS observations, median(geolocation_lat) AS latitude,
       median(geolocation_lng) AS longitude
FROM silver.geolocation
WHERE geolocation_lat BETWEEN -35 AND 6 AND geolocation_lng BETWEEN -75 AND -28
GROUP BY 1,2;
ALTER TABLE gold.dim_postal_area ADD PRIMARY KEY (zip_code_prefix, state);

CREATE TABLE meta.geo_coverage AS
SELECT 'customers' AS dataset, count(*) AS rows, count(g.zip_code_prefix) AS matched
FROM silver.customers c LEFT JOIN gold.dim_postal_area g
    ON c.customer_zip_code_prefix = g.zip_code_prefix AND c.customer_state = g.state
UNION ALL
SELECT 'sellers', count(*), count(g.zip_code_prefix)
FROM silver.sellers s LEFT JOIN gold.dim_postal_area g
    ON s.seller_zip_code_prefix = g.zip_code_prefix AND s.seller_state = g.state;
