-- Migration 006: Add regions to staff and region field to tickets

-- 1. Add region column to tickets (pulled from user profile at ticket creation time)
ALTER TABLE tickets
    ADD COLUMN IF NOT EXISTS region VARCHAR(100);

CREATE INDEX IF NOT EXISTS idx_tickets_region ON tickets(region);

-- 2. Create staff_regions junction table
CREATE TABLE IF NOT EXISTS staff_regions (
    staff_id  UUID NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    region    VARCHAR(100) NOT NULL,
    PRIMARY KEY (staff_id, region)
);

CREATE INDEX IF NOT EXISTS idx_staff_regions_staff ON staff_regions(staff_id);
