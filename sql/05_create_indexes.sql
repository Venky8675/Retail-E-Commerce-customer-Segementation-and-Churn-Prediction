CREATE INDEX IF NOT EXISTS idx_retail_customer_id
ON raw.retail_transactions(customer_id);

CREATE INDEX IF NOT EXISTS idx_retail_invoice_date
ON raw.retail_transactions(invoice_date);

CREATE INDEX IF NOT EXISTS idx_retail_invoice
ON raw.retail_transactions(invoice);

CREATE INDEX IF NOT EXISTS idx_retail_stock_code
ON raw.retail_transactions(stock_code);

CREATE INDEX IF NOT EXISTS idx_retail_customer_date
ON raw.retail_transactions(customer_id, invoice_date);

ANALYZE raw.retail_transactions;