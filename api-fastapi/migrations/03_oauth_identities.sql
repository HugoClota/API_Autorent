
BEGIN;

CREATE TABLE IF NOT EXISTS oauth_identities (

    provider VARCHAR(20) NOT NULL
        CHECK (provider IN ('google', 'github')),

    provider_subject VARCHAR(255) NOT NULL,

    user_id BIGINT NOT NULL
        REFERENCES users(id)
        ON DELETE CASCADE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    PRIMARY KEY (provider, provider_subject),

    UNIQUE (provider, user_id)
);

COMMIT;
