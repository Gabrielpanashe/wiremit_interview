-- (a) PENDING transfers older than 1 hour, oldest first.
SELECT t.id AS transfer_id,
       c.full_name AS customer_name,
       r.full_name AS recipient_name,
       t.amount, t.fee, t.total, t.status, t.created_at
FROM transfers t
JOIN customers  c ON c.id = t.customer_id
JOIN recipients r ON r.id = t.recipient_id
WHERE t.status = 'PENDING'
  AND t.created_at < now() - interval '1 hour'
ORDER BY t.created_at ASC;

-- (b) Total amount and total fees per customer for the current calendar month
-- in Harare time, highest total amount first.
-- Assumption: only PENDING and PAID transfers are counted, because no fee is
-- earned on FAILED or CANCELLED transfers.
SELECT c.full_name AS customer_name,
       SUM(t.amount) AS total_amount,
       SUM(t.fee)    AS total_fees
FROM transfers t
JOIN customers c ON c.id = t.customer_id
WHERE date_trunc('month', t.created_at AT TIME ZONE 'Africa/Harare')
    = date_trunc('month', now() AT TIME ZONE 'Africa/Harare')
  AND t.status IN ('PENDING', 'PAID')
  -- To include all statuses, comment out the status line above.
GROUP BY c.id, c.full_name
ORDER BY total_amount DESC;

-- (c) Customers who have never sent a transfer.
-- NOT EXISTS is used because NOT IN returns wrong results if a NULL appears.
SELECT c.id, c.full_name, c.email
FROM customers c
WHERE NOT EXISTS (
    SELECT 1 FROM transfers t WHERE t.customer_id = c.id
);
