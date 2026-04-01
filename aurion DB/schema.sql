CREATE TABLE IF NOT EXISTS sensor_data (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(50) NOT NULL,
    timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    voltage REAL NOT NULL,
    current REAL NOT NULL,
    
    temperature FLOAT NOT NULL,
    humidity FLOAT NOT NULL,
    UNIQUE(sensor_id, timestamp)
);