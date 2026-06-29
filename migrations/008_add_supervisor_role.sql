-- Migration 008: Add 'supervisor' role for escalation of unresolved tickets

ALTER TABLE staff DROP CONSTRAINT IF EXISTS staff_role_check;

ALTER TABLE staff
    ADD CONSTRAINT staff_role_check
    CHECK (role IN ('agent', 'admin', 'supervisor'));
