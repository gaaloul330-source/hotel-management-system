

DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS factures;
DROP TABLE IF EXISTS paiements;
DROP TABLE IF EXISTS reservations;
DROP TABLE IF EXISTS chambres;
DROP TABLE IF EXISTS clients;
DROP TABLE IF EXISTS utilisateurs;
DROP TABLE IF EXISTS types_chambres;
DROP TABLE IF EXISTS methodes_paiement;


CREATE TABLE types_chambres (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nom VARCHAR(100) NOT NULL,           -- Standard, Deluxe, Suite, Prestige
    description TEXT,
    capacite INT NOT NULL DEFAULT 2,
    amenites JSON,                        -- ["WiFi", "Minibar", "Jacuzzi", ...]
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE chambres (
    id INT PRIMARY KEY AUTO_INCREMENT,
    numero VARCHAR(10) NOT NULL UNIQUE,   -- 101, 202, P1 (Penthouse)
    type_id INT NOT NULL,
    etage INT NOT NULL,
    prix_nuit DECIMAL(10,2) NOT NULL,
    superficie INT,                       -- en m²
    vue VARCHAR(100),                     -- "Vue mer", "Vue jardin", "Vue ville"
    statut ENUM('libre', 'occupee', 'maintenance', 'reservee') DEFAULT 'libre',
    publiee BOOLEAN DEFAULT TRUE,
    description TEXT,
    images JSON,                          -- ["url1.jpg", "url2.jpg"]
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (type_id) REFERENCES types_chambres(id)
);


CREATE TABLE utilisateurs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nom VARCHAR(100) NOT NULL,
    prenom VARCHAR(100) NOT NULL,
    email VARCHAR(200) UNIQUE NOT NULL,
    mot_de_passe VARCHAR(255) NOT NULL,   -- bcrypt hash
    role ENUM('admin', 'receptionniste', 'comptable') NOT NULL,
    telephone VARCHAR(20),
    actif BOOLEAN DEFAULT TRUE,
    derniere_connexion TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE clients (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nom VARCHAR(100) NOT NULL,
    prenom VARCHAR(100) NOT NULL,
    email VARCHAR(200) UNIQUE NOT NULL,
    mot_de_passe VARCHAR(255),            
    telephone VARCHAR(20),
    nationalite VARCHAR(100),
    numero_passeport VARCHAR(50),
    date_naissance DATE,
    adresse TEXT,
    preferences JSON,                     -- {"etage": "haut", "vue": "mer"}
    total_sejours INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);


CREATE TABLE reservations (
    id INT PRIMARY KEY AUTO_INCREMENT,
    reference VARCHAR(20) UNIQUE NOT NULL, 
    client_id INT NOT NULL,
    chambre_id INT NOT NULL,
    date_arrivee DATE NOT NULL,
    date_depart DATE NOT NULL,
    nombre_nuits INT GENERATED ALWAYS AS (DATEDIFF(date_depart, date_arrivee)) STORED,
    nombre_adultes INT DEFAULT 1,
    nombre_enfants INT DEFAULT 0,
    statut ENUM('en_attente', 'confirmee', 'checkin', 'checkout', 'annulee') DEFAULT 'en_attente',
    prix_total DECIMAL(10,2) NOT NULL,
    demandes_speciales TEXT,
    receptionniste_id INT,                
    date_checkin TIMESTAMP,
    date_checkout TIMESTAMP,
    source ENUM('direct', 'online', 'agence', 'telephone') DEFAULT 'online',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (client_id) REFERENCES clients(id),
    FOREIGN KEY (chambre_id) REFERENCES chambres(id),
    FOREIGN KEY (receptionniste_id) REFERENCES utilisateurs(id)
);


CREATE TABLE methodes_paiement (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nom VARCHAR(100) NOT NULL,            -- "Visa", "Mastercard", "Espèces", "Virement"
    type ENUM('carte', 'especes', 'virement', 'cheque') NOT NULL,
    actif BOOLEAN DEFAULT TRUE,
    frais_pourcentage DECIMAL(5,2) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE paiements (
    id INT PRIMARY KEY AUTO_INCREMENT,
    reservation_id INT NOT NULL,
    methode_id INT NOT NULL,
    montant DECIMAL(10,2) NOT NULL,
    statut ENUM('en_attente', 'complete', 'rembourse', 'echoue') DEFAULT 'en_attente',
    reference_transaction VARCHAR(100),
    date_paiement TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    enregistre_par INT,                   -- ID utilisateur (réceptionniste/comptable)
    notes TEXT,
    FOREIGN KEY (reservation_id) REFERENCES reservations(id),
    FOREIGN KEY (methode_id) REFERENCES methodes_paiement(id),
    FOREIGN KEY (enregistre_par) REFERENCES utilisateurs(id)
);


CREATE TABLE factures (
    id INT PRIMARY KEY AUTO_INCREMENT,
    numero VARCHAR(20) UNIQUE NOT NULL,   -- FAC-2024-001234
    reservation_id INT NOT NULL,
    montant_ht DECIMAL(10,2) NOT NULL,
    tva_pourcentage DECIMAL(5,2) DEFAULT 10,
    montant_tva DECIMAL(10,2),
    montant_ttc DECIMAL(10,2) NOT NULL,
    date_emission TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    date_echeance DATE,
    statut ENUM('emise', 'payee', 'en_retard', 'annulee') DEFAULT 'emise',
    FOREIGN KEY (reservation_id) REFERENCES reservations(id)
);


CREATE TABLE notifications (
    id INT PRIMARY KEY AUTO_INCREMENT,
    destinataire_type ENUM('client', 'utilisateur') NOT NULL,
    destinataire_id INT NOT NULL,
    type ENUM('reservation', 'checkin', 'checkout', 'paiement', 'alerte', 'confirmation') NOT NULL,
    titre VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    lue BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


CREATE INDEX idx_reservations_dates ON reservations(date_arrivee, date_depart);
CREATE INDEX idx_reservations_statut ON reservations(statut);
CREATE INDEX idx_chambres_statut ON chambres(statut);
CREATE INDEX idx_paiements_date ON paiements(date_paiement);
CREATE INDEX idx_clients_email ON clients(email);


INSERT INTO types_chambres (nom, description, capacite, amenites) VALUES
('Classique', 'Chambre élégante avec vue sur le jardin', 2, '["WiFi Premium", "TV 4K", "Climatisation", "Coffre-fort"]'),
('Deluxe', 'Chambre spacieuse avec balcon privé', 2, '["WiFi Premium", "TV 4K", "Minibar", "Balcon", "Vue panoramique"]'),
('Suite Junior', 'Suite avec salon séparé et vue mer', 2, '["WiFi Premium", "TV 4K", "Minibar", "Jacuzzi", "Salon privé", "Service chambre 24h"]'),
('Suite Prestige', 'Suite luxueuse avec terrasse et butler', 4, '["WiFi Premium", "TV 4K", "Minibar", "Jacuzzi", "Terrasse", "Butler privé", "Salle à manger"]'),
('Penthouse', 'Penthouse exclusif avec piscine privée', 6, '["WiFi Premium", "Home Cinéma", "Cuisine équipée", "Piscine privée", "Terrasse 360°", "Butler", "Sécurité"]');


INSERT INTO methodes_paiement (nom, type, actif, frais_pourcentage) VALUES
('Visa', 'carte', TRUE, 1.5),
('Mastercard', 'carte', TRUE, 1.5),
('American Express', 'carte', TRUE, 2.5),
('Espèces', 'especes', TRUE, 0),
('Virement Bancaire', 'virement', TRUE, 0),
('Chèque', 'cheque', TRUE, 0);

INSERT INTO chambres (numero, type_id, etage, prix_nuit, superficie, vue, statut, description) VALUES
('101', 1, 1, 250.00, 28, 'Vue jardin', 'libre', 'Chambre classique au calme, décorée avec goût'),
('102', 1, 1, 250.00, 28, 'Vue jardin', 'libre', 'Chambre classique avec vue sur les jardins'),
('201', 2, 2, 380.00, 35, 'Vue ville', 'libre', 'Chambre Deluxe avec balcon et vue sur la ville'),
('202', 2, 2, 380.00, 35, 'Vue panoramique', 'occupee', 'Chambre Deluxe avec vue panoramique exceptionnelle'),
('301', 3, 3, 650.00, 55, 'Vue mer', 'libre', 'Suite Junior avec jacuzzi et vue mer imprenable'),
('302', 3, 3, 650.00, 55, 'Vue mer', 'reservee', 'Suite Junior lumineuse avec accès direct à la terrasse'),
('401', 4, 4, 1200.00, 90, 'Vue mer panoramique', 'libre', 'Suite Prestige avec butler personnel et terrasse privée'),
('501', 5, 5, 2500.00, 200, 'Vue 360°', 'maintenance', 'Penthouse exclusif - La quintessence du luxe');

INSERT INTO utilisateurs (nom, prenom, email, mot_de_passe, role) VALUES
('Dupont', 'Alexandre', 'admin@grandpalais.com', '$2b$12$hashed_password_here', 'admin'),
('Martin', 'Sophie', 'reception@grandpalais.com', '$2b$12$hashed_password_here', 'receptionniste'),
('Bernard', 'Julien', 'comptable@grandpalais.com', '$2b$12$hashed_password_here', 'comptable');


INSERT INTO clients (nom, prenom, email, telephone, nationalite) VALUES
('Laurent', 'Marie', 'marie.laurent@email.com', '+33 6 12 34 56 78', 'Française'),
('Al-Rashid', 'Khalid', 'khalid@email.ae', '+971 50 123 4567', 'Émiratie'),
('Johnson', 'William', 'w.johnson@email.com', '+1 212 555 0100', 'Américaine');