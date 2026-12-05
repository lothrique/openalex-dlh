-- Runs once, on the first start with an empty data volume.
-- One database per service: Lakekeeper and Airflow
CREATE DATABASE lakekeeper;
CREATE DATABASE airflow;
