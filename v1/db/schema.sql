CREATE DATABASE IF NOT EXISTS utas CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE utas;

CREATE TABLE Lignes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  code VARCHAR(20) NOT NULL UNIQUE,
  nom VARCHAR(120) NOT NULL,
  point_depart VARCHAR(120) NOT NULL,
  point_arrivee VARCHAR(120) NOT NULL,
  description TEXT NULL,
  actif BOOLEAN NOT NULL DEFAULT TRUE,
  CHECK (point_depart <> point_arrivee)
);

CREATE TABLE Arrets (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nom VARCHAR(120) NOT NULL UNIQUE,
  localisation VARCHAR(255) NOT NULL,
  actif BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE Ligne_Arrets (
  ligne_id INT NOT NULL,
  arret_id INT NOT NULL,
  ordre INT NOT NULL,
  PRIMARY KEY (ligne_id, arret_id),
  UNIQUE KEY uq_ligne_ordre (ligne_id, ordre),
  FOREIGN KEY (ligne_id) REFERENCES Lignes(id),
  FOREIGN KEY (arret_id) REFERENCES Arrets(id),
  CHECK (ordre > 0)
);

CREATE TABLE Vehicules (
  id INT AUTO_INCREMENT PRIMARY KEY,
  immatriculation VARCHAR(30) NOT NULL UNIQUE,
  type VARCHAR(60) NOT NULL,
  capacite INT NOT NULL,
  statut ENUM('disponible','en_service','maintenance','indisponible') NOT NULL DEFAULT 'disponible',
  CHECK (capacite > 0)
);

CREATE TABLE Trajets (
  id INT AUTO_INCREMENT PRIMARY KEY,
  ligne_id INT NOT NULL,
  vehicule_id INT NOT NULL,
  date_trajet DATE NOT NULL,
  depart_prevu DATETIME NOT NULL,
  arrivee_prevue DATETIME NOT NULL,
  depart_reel DATETIME NULL,
  arrivee_reelle DATETIME NULL,
  statut ENUM('planifie','realise','annule','interrompu') NOT NULL DEFAULT 'planifie',
  FOREIGN KEY (ligne_id) REFERENCES Lignes(id),
  FOREIGN KEY (vehicule_id) REFERENCES Vehicules(id),
  CHECK (arrivee_prevue > depart_prevu),
  CHECK (TIMESTAMPDIFF(HOUR, depart_prevu, arrivee_prevue) < 24),
  CHECK (statut <> 'realise' OR (depart_reel IS NOT NULL AND arrivee_reelle IS NOT NULL))
);

CREATE TABLE Incidents (
  id INT AUTO_INCREMENT PRIMARY KEY,
  trajet_id INT NOT NULL,
  date_heure DATETIME NOT NULL,
  type ENUM('embouteillage','panne','difficulte_circulation','arret_prolonge','autre') NOT NULL,
  description TEXT NOT NULL,
  gravite ENUM('faible','moyen','eleve') NOT NULL,
  duree_minutes INT NOT NULL DEFAULT 0,
  FOREIGN KEY (trajet_id) REFERENCES Trajets(id),
  CHECK (duree_minutes >= 0)
);

CREATE INDEX ix_trajets_date ON Trajets(date_trajet);
CREATE INDEX ix_trajets_ligne ON Trajets(ligne_id);
CREATE INDEX ix_incidents_date ON Incidents(date_heure);
