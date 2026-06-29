-- Migration: Add group_id column to systems table
ALTER TABLE systems ADD COLUMN group_id BIGINT;
