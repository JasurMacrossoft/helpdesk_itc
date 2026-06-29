-- Up migration
ALTER TABLE staff ADD COLUMN tg_user_id BIGINT;
ALTER TABLE staff ADD COLUMN tg_username VARCHAR(255);

CREATE TABLE staff_systems (
    staff_id UUID NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    system_id UUID NOT NULL REFERENCES systems(id) ON DELETE CASCADE,
    PRIMARY KEY (staff_id, system_id)
);
