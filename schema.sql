-- Executado automaticamente ao iniciar a aplicação. Datas em Unix/UTC.
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL CHECK (length(name) BETWEEN 2 AND 80),
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    last_login_at INTEGER
);

-- Somente o hash do token é salvo; o token original fica no cookie assinado.
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    previous_login_at INTEGER
);

CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_expiry ON sessions(expires_at);

-- Expansão da Arena: preserva todas as contas e sessões já existentes.
CREATE TABLE IF NOT EXISTS battles (
    id TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    player_species TEXT NOT NULL,
    opponent_species TEXT NOT NULL,
    player_hp INTEGER NOT NULL CHECK (player_hp >= 0),
    opponent_hp INTEGER NOT NULL CHECK (opponent_hp >= 0),
    turn INTEGER NOT NULL DEFAULT 1,
    cooldown INTEGER NOT NULL DEFAULT 0,
    charge INTEGER NOT NULL DEFAULT 0 CHECK (charge BETWEEN 0 AND 3),
    guard_streak INTEGER NOT NULL DEFAULT 0 CHECK (guard_streak >= 0),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'won', 'lost', 'abandoned')),
    log TEXT NOT NULL DEFAULT '[]',
    unlocked_species TEXT,
    created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_battles_user ON battles(user_id, created_at);
CREATE UNIQUE INDEX IF NOT EXISTS idx_battles_active ON battles(user_id) WHERE status = 'active';
