-- Migration 005: Add user profile fields, remove org_tin from tickets, drop organizations table

-- 1. Add new profile fields to telegram_users
ALTER TABLE telegram_users
    ADD COLUMN IF NOT EXISTS full_name        VARCHAR(255),
    ADD COLUMN IF NOT EXISTS pinfl            VARCHAR(14),
    ADD COLUMN IF NOT EXISTS region           VARCHAR(100),
    ADD COLUMN IF NOT EXISTS district         VARCHAR(100),
    ADD COLUMN IF NOT EXISTS organisation_name VARCHAR(255);

-- 2. Add organisation_name to tickets (new replacement for org_tin)
ALTER TABLE tickets
    ADD COLUMN IF NOT EXISTS organisation_name VARCHAR(255);

-- 3. Drop the org_tin foreign key constraint
ALTER TABLE tickets
    DROP CONSTRAINT IF EXISTS tickets_org_tin_fkey;

-- 4. Drop old org_tin index
DROP INDEX IF EXISTS idx_tickets_org_tin;

-- 5. Drop org_tin column from tickets
ALTER TABLE tickets
    DROP COLUMN IF EXISTS org_tin;

-- 6. Drop the organizations table (no longer needed)
DROP TABLE IF EXISTS organizations CASCADE;

-- 7. Create index on new organisation_name column
CREATE INDEX IF NOT EXISTS idx_tickets_organisation_name ON tickets(organisation_name);
