DROP DATABASE IF EXISTS ehr;  -- rerunning this file erases the data
CREATE DATABASE ehr;
USE ehr;

CREATE TABLE patients (
  id CHAR(36) PRIMARY KEY,
  birthdate DATE NOT NULL,
  deathdate DATE,
  prefix VARCHAR(10),
  first_name VARCHAR(100) NOT NULL,
  last_name VARCHAR(100) NOT NULL,
  gender CHAR(1),
  marital CHAR(1),
  phone VARCHAR(20),
  address VARCHAR(255),
  city VARCHAR(100),
  state VARCHAR(100),
  zip VARCHAR(10)
);

CREATE TABLE providers (
  id CHAR(36) PRIMARY KEY,
  name VARCHAR(150) NOT NULL,
  gender CHAR(1),
  speciality VARCHAR(100)
);

CREATE TABLE encounters (
  id CHAR(36) PRIMARY KEY,
  patient_id CHAR(36) NOT NULL,
  provider_id CHAR(36),
  start_time DATETIME NOT NULL,
  stop_time DATETIME,
  encounter_class VARCHAR(50),
  description VARCHAR(255),
  reason VARCHAR(255),
  FOREIGN KEY (patient_id) REFERENCES patients(id),
  FOREIGN KEY (provider_id) REFERENCES providers(id)
);

CREATE TABLE conditions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  patient_id CHAR(36) NOT NULL,
  encounter_id CHAR(36),
  start_date DATE,
  stop_date DATE,
  description VARCHAR(255),
  FOREIGN KEY (patient_id) REFERENCES patients(id),
  FOREIGN KEY (encounter_id) REFERENCES encounters(id)
);

CREATE TABLE medications (
  id INT AUTO_INCREMENT PRIMARY KEY,
  patient_id CHAR(36) NOT NULL,
  encounter_id CHAR(36),
  start_date DATETIME,
  stop_date DATETIME,
  description VARCHAR(500),
  reason VARCHAR(255),
  FOREIGN KEY (patient_id) REFERENCES patients(id),
  FOREIGN KEY (encounter_id) REFERENCES encounters(id)
);

CREATE TABLE allergies (
  id INT AUTO_INCREMENT PRIMARY KEY,
  patient_id CHAR(36) NOT NULL,
  encounter_id CHAR(36),
  start_date DATE,
  stop_date DATE,
  description VARCHAR(255),
  category VARCHAR(50),
  reaction VARCHAR(255),
  severity VARCHAR(20),
  FOREIGN KEY (patient_id) REFERENCES patients(id),
  FOREIGN KEY (encounter_id) REFERENCES encounters(id)
);

CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('doctor', 'receptionist') NOT NULL
);

CREATE TABLE appointments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  patient_id CHAR(36) NOT NULL,
  provider_id CHAR(36) NOT NULL,
  appointment_time DATETIME NOT NULL,
  reason VARCHAR(255),
  UNIQUE (provider_id, appointment_time),
  FOREIGN KEY (patient_id) REFERENCES patients(id),
  FOREIGN KEY (provider_id) REFERENCES providers(id)
);
ALTER TABLE patients ADD INDEX (last_name, first_name);
ALTER TABLE encounters ADD INDEX (start_time);
ALTER TABLE conditions ADD INDEX (start_date);
ALTER TABLE medications ADD INDEX (start_date);
ALTER TABLE allergies ADD INDEX (start_date);