-- 1. Table des mesures

CREATE TABLE IF NOT EXISTS measurements (

    id BIGSERIAL PRIMARY KEY,

    room_id VARCHAR(20) NOT NULL,

    timestamp TIMESTAMPTZ NOT NULL,

    temperature NUMERIC(5, 2) NOT NULL,

    humidity NUMERIC(5, 2) NOT NULL,

    co2 INTEGER NOT NULL,

    occupancy INTEGER NOT NULL,

    ventilation_on BOOLEAN NOT NULL,

    status VARCHAR(20) NOT NULL,

    processed_at TIMESTAMPTZ NOT NULL,

    CONSTRAINT check_room_id
        CHECK (room_id IN ('room_a', 'room_b', 'room_c')),

    CONSTRAINT check_temperature
        CHECK (temperature BETWEEN 15 AND 40),

    CONSTRAINT check_humidity
        CHECK (humidity BETWEEN 20 AND 90),

    CONSTRAINT check_co2
        CHECK (co2 BETWEEN 400 AND 2500),

    CONSTRAINT check_occupancy
        CHECK (occupancy >= 0),

    CONSTRAINT check_status
        CHECK (status IN ('NORMAL', 'WARNING', 'CRITICAL'))
);


-- 2. Table des alertes

CREATE TABLE IF NOT EXISTS alerts (

    id BIGSERIAL PRIMARY KEY,

    measurement_id BIGINT NOT NULL,

    type VARCHAR(30) NOT NULL,

    level VARCHAR(20) NOT NULL,

    value NUMERIC(10, 2) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_alert_measurement
        FOREIGN KEY (measurement_id)
        REFERENCES measurements(id)
        ON DELETE CASCADE,

    CONSTRAINT check_alert_type
        CHECK (type IN ('temperature', 'humidity', 'co2')),

    CONSTRAINT check_alert_level
        CHECK (level IN ('WARNING', 'CRITICAL'))
);


-- 3. Index pour optimiser les recherches

CREATE INDEX IF NOT EXISTS idx_measurements_room_timestamp
ON measurements (room_id, timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_alerts_measurement
ON alerts (measurement_id);

CREATE INDEX IF NOT EXISTS idx_alerts_created_at
ON alerts (created_at DESC);
