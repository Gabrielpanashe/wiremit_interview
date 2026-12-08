-- Fictional sample data. No explicit ids: identity columns assign 1, 2, 3...
-- in insert order (the order below matters). Dates are relative to now(),
-- so the queries return results whatever day this is run.

INSERT INTO customers (full_name, email) VALUES
    ('Tariro Moyo',      'tariro.moyo@example.com'),
    ('Farai Dube',       'farai.dube@example.com'),
    ('Nyasha Banda',     'nyasha.banda@example.com'),
    ('Kudakwashe Phiri', 'kudakwashe.phiri@example.com');

INSERT INTO recipients (customer_id, full_name, phone_number) VALUES
    (1, 'Chipo Moyo',        '+263770000001'),
    (1, 'Tatenda Sibanda',   '+263770000002'),
    (2, 'Rumbidzai Dube',    '+263770000003'),
    (3, 'Simbarashe Banda',  '+263770000004'),
    (4, 'Vimbai Phiri',      '+263770000005');

-- Customer 4 has a recipient but never sends a transfer.
INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    (1, 1,  100.00,  3.00,  103.00, 'PENDING',   now() - interval '3 hours'),
    (1, 2,   50.00,  2.00,   52.00, 'PENDING',   now() - interval '2 hours'),
    (1, 1,  250.00,  7.50,  257.50, 'PAID',      now() - interval '1 day'),
    (1, 2, 1000.00, 30.00, 1030.00, 'PAID',      now() - interval '40 days'),
    (2, 3,   66.67,  2.00,   68.67, 'PENDING',   now() - interval '20 minutes'),
    (2, 3,  500.00, 15.00,  515.00, 'PAID',      now() - interval '2 days'),
    (2, 3,   75.00,  2.25,   77.25, 'FAILED',    now() - interval '3 days'),
    (2, 3,   10.00,  2.00,   12.00, 'CANCELLED', now() - interval '5 hours'),
    (3, 4,  333.33, 10.00,  343.33, 'PAID',      now() - interval '6 hours'),
    (3, 4,  120.00,  3.60,  123.60, 'PENDING',   now() - interval '26 hours'),
    (3, 4,   45.50,  2.00,   47.50, 'CANCELLED', now() - interval '70 days'),
    (3, 4,  800.00, 24.00,  824.00, 'FAILED',    now() - interval '35 days');
