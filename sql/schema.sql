CREATE TABLE providers (
    provider_id   INT PRIMARY KEY,
    specialty     TEXT NOT NULL,
    state         TEXT NOT NULL,
    years_active  INT  NOT NULL
);

CREATE TABLE patients (
    patient_id    INT PRIMARY KEY,
    birth_year    INT  NOT NULL,
    gender        TEXT NOT NULL,      -- 'F' | 'M' | 'O'
    state         TEXT NOT NULL
);

CREATE TABLE encounters (
    encounter_id  INT PRIMARY KEY,
    patient_id    INT NOT NULL REFERENCES patients(patient_id),
    provider_id   INT NOT NULL REFERENCES providers(provider_id),
    encounter_date DATE NOT NULL,
    encounter_type TEXT NOT NULL,     -- 'inpatient'|'outpatient'|'emergency'|'telehealth'
    diagnosis_group TEXT NOT NULL     -- coarse category, e.g. 'cardiology'
);

CREATE TABLE claims (
    claim_id       INT PRIMARY KEY,
    encounter_id   INT NOT NULL REFERENCES encounters(encounter_id),
    submitted_date DATE NOT NULL,
    claim_amount   NUMERIC(10,2) NOT NULL,
    paid_amount    NUMERIC(10,2) NOT NULL,
    status         TEXT NOT NULL      -- 'paid'|'denied'|'pending'
);

CREATE INDEX idx_enc_provider ON encounters(provider_id);
CREATE INDEX idx_enc_patient  ON encounters(patient_id);
CREATE INDEX idx_claims_enc   ON claims(encounter_id);
