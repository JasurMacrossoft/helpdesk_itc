-- Migration 007: Track all Telegram group chats the bot is a member of.

CREATE TABLE IF NOT EXISTS telegram_chats (
    chat_id       BIGINT PRIMARY KEY,
    title         VARCHAR(255),
    type          VARCHAR(32),
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    added_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_telegram_chats_active ON telegram_chats(is_active);

-- Backfill from any groups we've already seen messages from.
INSERT INTO telegram_chats (chat_id, title, type, is_active, added_at, last_seen_at)
SELECT
    gm.group_id,
    NULL,
    NULL,
    TRUE,
    MIN(gm.created_at),
    MAX(gm.created_at)
FROM group_messages gm
GROUP BY gm.group_id
ON CONFLICT (chat_id) DO NOTHING;
