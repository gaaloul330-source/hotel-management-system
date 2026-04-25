"""
GRAND PALAIS HOTEL - Backend API (Flask)
=========================================
"""

# ✅ TOUS les imports en haut — une seule fois
from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from datetime import datetime, timedelta, date
from functools import wraps
import os, random, string

# ============================================================
# CONFIGURATION
# ============================================================
app = Flask(__name__)
CORS(app)

app.config.update(
    SQLALCHEMY_DATABASE_URI='sqlite:///hotel.db',
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    JWT_SECRET_KEY='grandpalais-secret-key-2024',
    SECRET_KEY='flask-secret-2024'
)

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
jwt = JWTManager(app)

# ============================================================
# MODÈLES
# ============================================================

class TypeChambre(db.Model):
    __tablename__ = 'types_chambres'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    capacite = db.Column(db.Integer, default=2)
    amenites = db.Column(db.JSON)
    chambres = db.relationship('Chambre', backref='type', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'nom': self.nom,
            'description': self.description,
            'capacite': self.capacite,
            'amenites': self.amenites
        }

class Chambre(db.Model):
    __tablename__ = 'chambres'
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(10), unique=True, nullable=False)
    type_id = db.Column(db.Integer, db.ForeignKey('types_chambres.id'), nullable=False)
    etage = db.Column(db.Integer, nullable=False)
    prix_nuit = db.Column(db.Numeric(10, 2), nullable=False)
    superficie = db.Column(db.Integer)
    vue = db.Column(db.String(100))
    statut = db.Column(db.String(20), default='libre')  # ✅ String au lieu de Enum (SQLite compatible)
    publiee = db.Column(db.Boolean, default=True)
    description = db.Column(db.Text)
    images = db.Column(db.JSON)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'numero': self.numero,
            'type_id': self.type_id,
            'type': self.type.to_dict() if self.type else None,
            'etage': self.etage,
            'prix_nuit': float(self.prix_nuit),
            'superficie': self.superficie,
            'vue': self.vue,
            'statut': self.statut,
            'publiee': self.publiee,
            'description': self.description,
            'images': self.images
        }

class Utilisateur(db.Model):
    __tablename__ = 'utilisateurs'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    mot_de_passe = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # ✅ String au lieu de Enum
    telephone = db.Column(db.String(20))
    actif = db.Column(db.Boolean, default=True)
    derniere_connexion = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'nom': self.nom,
            'prenom': self.prenom,
            'email': self.email,
            'role': self.role,
            'telephone': self.telephone,
            'actif': self.actif
        }

class Client(db.Model):
    __tablename__ = 'clients'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    mot_de_passe = db.Column(db.String(255))
    telephone = db.Column(db.String(20))
    nationalite = db.Column(db.String(100))
    numero_passeport = db.Column(db.String(50))
    adresse = db.Column(db.Text)
    total_sejours = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'nom': self.nom,
            'prenom': self.prenom,
            'email': self.email,
            'telephone': self.telephone,
            'nationalite': self.nationalite,
            'total_sejours': self.total_sejours
        }

class Reservation(db.Model):
    __tablename__ = 'reservations'
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(20), unique=True, nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    chambre_id = db.Column(db.Integer, db.ForeignKey('chambres.id'), nullable=False)
    date_arrivee = db.Column(db.Date, nullable=False)
    date_depart = db.Column(db.Date, nullable=False)
    nombre_adultes = db.Column(db.Integer, default=1)
    nombre_enfants = db.Column(db.Integer, default=0)
    statut = db.Column(db.String(20), default='en_attente')  # ✅ String
    prix_total = db.Column(db.Numeric(10, 2), nullable=False)
    demandes_speciales = db.Column(db.Text)
    receptionniste_id = db.Column(db.Integer, db.ForeignKey('utilisateurs.id'))
    date_checkin = db.Column(db.DateTime)
    date_checkout = db.Column(db.DateTime)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    client = db.relationship('Client', backref='reservations')
    chambre = db.relationship('Chambre', backref='reservations')
    receptionniste = db.relationship('Utilisateur', backref='reservations_gerees')

    def nombre_nuits(self):
        return (self.date_depart - self.date_arrivee).days

    def to_dict(self):
        return {
            'id': self.id,
            'reference': self.reference,
            'client': self.client.to_dict() if self.client else None,
            'chambre': self.chambre.to_dict() if self.chambre else None,
            'date_arrivee': self.date_arrivee.isoformat(),
            'date_depart': self.date_depart.isoformat(),
            'nombre_nuits': self.nombre_nuits(),
            'nombre_adultes': self.nombre_adultes,
            'nombre_enfants': self.nombre_enfants,
            'statut': self.statut,
            'prix_total': float(self.prix_total),
            'demandes_speciales': self.demandes_speciales,
            'date_checkin': self.date_checkin.isoformat() if self.date_checkin else None,
            'date_checkout': self.date_checkout.isoformat() if self.date_checkout else None,
            'created_at': self.created_at.isoformat()
        }

class Paiement(db.Model):
    __tablename__ = 'paiements'
    id = db.Column(db.Integer, primary_key=True)
    reservation_id = db.Column(db.Integer, db.ForeignKey('reservations.id'), nullable=False)
    methode_id = db.Column(db.Integer, db.ForeignKey('methodes_paiement.id'), nullable=False)
    montant = db.Column(db.Numeric(10, 2), nullable=False)
    statut = db.Column(db.String(20), default='en_attente')  # ✅ String
    reference_transaction = db.Column(db.String(100))
    date_paiement = db.Column(db.DateTime, default=datetime.utcnow)
    enregistre_par = db.Column(db.Integer, db.ForeignKey('utilisateurs.id'))
    notes = db.Column(db.Text)

    reservation = db.relationship('Reservation', backref='paiements')

    def to_dict(self):
        return {
            'id': self.id,
            'reservation_id': self.reservation_id,
            'montant': float(self.montant),
            'statut': self.statut,
            'reference_transaction': self.reference_transaction,
            'date_paiement': self.date_paiement.isoformat()
        }

class MethodePaiement(db.Model):
    __tablename__ = 'methodes_paiement'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # ✅ String
    actif = db.Column(db.Boolean, default=True)
    frais_pourcentage = db.Column(db.Numeric(5, 2), default=0)

    def to_dict(self):
        return {
            'id': self.id,
            'nom': self.nom,
            'type': self.type,
            'actif': self.actif,
            'frais_pourcentage': float(self.frais_pourcentage)
        }

class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    destinataire_type = db.Column(db.String(20), nullable=False)
    destinataire_id = db.Column(db.Integer, nullable=False)
    type = db.Column(db.String(50), nullable=False)
    titre = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    lue = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'type': self.type,
            'titre': self.titre,
            'message': self.message,
            'lue': self.lue,
            'created_at': self.created_at.isoformat()
        }

# ============================================================
# UTILITAIRES
# ============================================================

def generer_reference():
    annee = datetime.now().year
    suffixe = ''.join(random.choices(string.digits, k=6))
    return f"GP-{annee}-{suffixe}"

def role_requis(*roles):
    def decorator(f):
        @wraps(f)
        @jwt_required()
        def decorated_function(*args, **kwargs):
            identity = get_jwt_identity()
            user = Utilisateur.query.get(identity['id'])
            if not user or user.role not in roles:
                return jsonify({'error': 'Accès non autorisé'}), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def verifier_disponibilite(chambre_id, date_arrivee, date_depart, reservation_id=None):
    query = Reservation.query.filter(
        Reservation.chambre_id == chambre_id,
        Reservation.statut.in_(['confirmee', 'en_attente', 'checkin']),
        Reservation.date_arrivee < date_depart,
        Reservation.date_depart > date_arrivee
    )
    if reservation_id:
        query = query.filter(Reservation.id != reservation_id)
    return query.count() == 0

# ============================================================
# ROUTES — FRONTEND
# ============================================================

@app.route('/')
def home():
    # ✅ Sert index.html directement sans passer par Jinja2
    return send_from_directory(os.path.dirname(os.path.abspath(__file__)), 'index.html')

# ============================================================
# ROUTES — AUTH
# ============================================================

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    user = Utilisateur.query.filter_by(email=data.get('email')).first()
    if user and user.actif and bcrypt.check_password_hash(user.mot_de_passe, data.get('password', '')):
        user.derniere_connexion = datetime.utcnow()
        db.session.commit()
        token = create_access_token(identity={'id': user.id, 'role': user.role})
        return jsonify({'token': token, 'user': user.to_dict()})
    return jsonify({'error': 'Identifiants invalides'}), 401

@app.route('/api/auth/client/login', methods=['POST'])
def client_login():
    data = request.get_json()
    client = Client.query.filter_by(email=data.get('email')).first()
    if client and client.mot_de_passe and bcrypt.check_password_hash(client.mot_de_passe, data.get('password', '')):
        token = create_access_token(identity={'id': client.id, 'role': 'client'})
        return jsonify({'token': token, 'client': client.to_dict()})
    return jsonify({'error': 'Identifiants invalides'}), 401

@app.route('/api/auth/client/register', methods=['POST'])
def client_register():
    data = request.get_json()
    if Client.query.filter_by(email=data.get('email')).first():
        return jsonify({'error': 'Email déjà utilisé'}), 400
    hashed = bcrypt.generate_password_hash(data['password']).decode('utf-8')
    client = Client(
        nom=data['nom'], prenom=data['prenom'],
        email=data['email'], mot_de_passe=hashed,
        telephone=data.get('telephone')
    )
    db.session.add(client)
    db.session.commit()
    token = create_access_token(identity={'id': client.id, 'role': 'client'})
    return jsonify({'token': token, 'client': client.to_dict()}), 201

# ============================================================
# ROUTES — CHAMBRES
# ============================================================

@app.route('/api/chambres', methods=['GET'])
def get_chambres():
    statut = request.args.get('statut')
    query = Chambre.query.filter_by(publiee=True)
    if statut:
        query = query.filter_by(statut=statut)
    return jsonify([c.to_dict() for c in query.all()])

@app.route('/api/chambres', methods=['POST'])
@role_requis('admin')
def create_chambre():
    data = request.get_json()
    chambre = Chambre(**data)
    db.session.add(chambre)
    db.session.commit()
    return jsonify(chambre.to_dict()), 201

@app.route('/api/chambres/<int:id>', methods=['PUT'])
@role_requis('admin')
def update_chambre(id):
    chambre = Chambre.query.get_or_404(id)
    data = request.get_json()
    for key, value in data.items():
        if hasattr(chambre, key):
            setattr(chambre, key, value)
    db.session.commit()
    return jsonify(chambre.to_dict())

# ============================================================
# ROUTES — RÉSERVATIONS
# ============================================================

@app.route('/api/reservations', methods=['GET'])
@jwt_required()
def get_reservations():
    identity = get_jwt_identity()
    query = Reservation.query
    if identity['role'] == 'client':
        query = query.filter_by(client_id=identity['id'])
    statut = request.args.get('statut')
    if statut:
        query = query.filter_by(statut=statut)
    reservations = query.order_by(Reservation.created_at.desc()).all()
    return jsonify([r.to_dict() for r in reservations])

@app.route('/api/reservations', methods=['POST'])
def create_reservation():
    data = request.get_json()
    date_arrivee = datetime.strptime(data['date_arrivee'], '%Y-%m-%d').date()
    date_depart = datetime.strptime(data['date_depart'], '%Y-%m-%d').date()

    if date_arrivee >= date_depart:
        return jsonify({'error': 'Dates invalides'}), 400

    if not verifier_disponibilite(data['chambre_id'], date_arrivee, date_depart):
        return jsonify({'error': 'Chambre non disponible pour ces dates'}), 409

    chambre = Chambre.query.get_or_404(data['chambre_id'])
    nuits = (date_depart - date_arrivee).days
    prix_total = float(chambre.prix_nuit) * nuits

    reservation = Reservation(
        reference=generer_reference(),
        client_id=data['client_id'],
        chambre_id=data['chambre_id'],
        date_arrivee=date_arrivee,
        date_depart=date_depart,
        nombre_adultes=data.get('nombre_adultes', 1),
        nombre_enfants=data.get('nombre_enfants', 0),
        prix_total=prix_total,
        demandes_speciales=data.get('demandes_speciales'),
        statut='en_attente'
    )
    chambre.statut = 'reservee'
    db.session.add(reservation)
    db.session.commit()
    return jsonify(reservation.to_dict()), 201

@app.route('/api/reservations/<int:id>/confirmer', methods=['POST'])
@role_requis('admin', 'receptionniste')
def confirmer_reservation(id):
    identity = get_jwt_identity()
    reservation = Reservation.query.get_or_404(id)
    reservation.statut = 'confirmee'
    reservation.receptionniste_id = identity['id']
    db.session.commit()
    return jsonify(reservation.to_dict())

@app.route('/api/reservations/<int:id>/checkin', methods=['POST'])
@role_requis('admin', 'receptionniste')
def checkin(id):
    reservation = Reservation.query.get_or_404(id)
    if reservation.statut != 'confirmee':
        return jsonify({'error': 'La réservation doit être confirmée'}), 400
    reservation.statut = 'checkin'
    reservation.date_checkin = datetime.utcnow()
    reservation.chambre.statut = 'occupee'
    db.session.commit()
    return jsonify(reservation.to_dict())

@app.route('/api/reservations/<int:id>/checkout', methods=['POST'])
@role_requis('admin', 'receptionniste')
def checkout(id):
    reservation = Reservation.query.get_or_404(id)
    if reservation.statut != 'checkin':
        return jsonify({'error': 'Le client doit être en check-in'}), 400
    reservation.statut = 'checkout'
    reservation.date_checkout = datetime.utcnow()
    reservation.chambre.statut = 'libre'
    reservation.client.total_sejours += 1
    db.session.commit()
    return jsonify(reservation.to_dict())

@app.route('/api/reservations/<int:id>/annuler', methods=['POST'])
@jwt_required()
def annuler_reservation(id):
    reservation = Reservation.query.get_or_404(id)
    reservation.statut = 'annulee'
    reservation.chambre.statut = 'libre'
    db.session.commit()
    return jsonify(reservation.to_dict())

# ============================================================
# ROUTES — PAIEMENTS
# ============================================================

@app.route('/api/paiements', methods=['GET'])
@role_requis('admin', 'comptable', 'receptionniste')
def get_paiements():
    paiements = Paiement.query.order_by(Paiement.date_paiement.desc()).all()
    return jsonify([p.to_dict() for p in paiements])

@app.route('/api/paiements', methods=['POST'])
@role_requis('admin', 'receptionniste', 'comptable')
def create_paiement():
    identity = get_jwt_identity()
    data = request.get_json()
    paiement = Paiement(
        reservation_id=data['reservation_id'],
        methode_id=data['methode_id'],
        montant=data['montant'],
        statut='complete',
        reference_transaction=f"TXN-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        enregistre_par=identity['id'],
        notes=data.get('notes')
    )
    db.session.add(paiement)
    db.session.commit()
    return jsonify(paiement.to_dict()), 201

# ============================================================
# ROUTES — DASHBOARD
# ============================================================

@app.route('/api/dashboard/stats', methods=['GET'])
@role_requis('admin', 'receptionniste', 'comptable')
def dashboard_stats():
    from sqlalchemy import func
    total_chambres = Chambre.query.count()
    chambres_occupees = Chambre.query.filter_by(statut='occupee').count()
    chambres_libres = Chambre.query.filter_by(statut='libre').count()
    revenus = db.session.query(func.sum(Paiement.montant)).filter_by(statut='complete').scalar() or 0
    return jsonify({
        'chambres': {
            'total': total_chambres,
            'occupees': chambres_occupees,
            'libres': chambres_libres,
            'taux_occupation': round(chambres_occupees / total_chambres * 100, 1) if total_chambres else 0
        },
        'reservations': {
            'total': Reservation.query.count(),
            'en_attente': Reservation.query.filter_by(statut='en_attente').count(),
            'checkin': Reservation.query.filter_by(statut='checkin').count(),
        },
        'revenus_total': float(revenus),
        'clients_total': Client.query.count()
    })

# ============================================================
# ROUTES — UTILISATEURS & CLIENTS
# ============================================================

@app.route('/api/utilisateurs', methods=['GET'])
@role_requis('admin')
def get_utilisateurs():
    return jsonify([u.to_dict() for u in Utilisateur.query.all()])

@app.route('/api/utilisateurs', methods=['POST'])
@role_requis('admin')
def create_utilisateur():
    data = request.get_json()
    hashed = bcrypt.generate_password_hash(data['password']).decode('utf-8')
    user = Utilisateur(
        nom=data['nom'], prenom=data['prenom'],
        email=data['email'], mot_de_passe=hashed,
        role=data['role'], telephone=data.get('telephone')
    )
    db.session.add(user)
    db.session.commit()
    return jsonify(user.to_dict()), 201

@app.route('/api/clients', methods=['GET'])
@role_requis('admin', 'receptionniste')
def get_clients():
    return jsonify([c.to_dict() for c in Client.query.all()])

@app.route('/api/methodes-paiement', methods=['GET'])
def get_methodes():
    return jsonify([m.to_dict() for m in MethodePaiement.query.filter_by(actif=True).all()])

# ============================================================
# INITIALISATION DB + DONNÉES DE DÉMO
# ============================================================

def init_demo_data():
    """Insère des données de démonstration si la DB est vide"""
    if Utilisateur.query.count() > 0:
        return  # Déjà initialisée

    print("📦 Insertion des données de démonstration...")

    # Types de chambres
    types = [
        TypeChambre(nom='Classique', description='Chambre élégante avec vue jardin', capacite=2),
        TypeChambre(nom='Deluxe', description='Chambre spacieuse avec balcon', capacite=2),
        TypeChambre(nom='Suite Junior', description='Suite avec salon et vue mer', capacite=2),
        TypeChambre(nom='Suite Prestige', description='Suite luxueuse avec butler', capacite=4),
        TypeChambre(nom='Penthouse', description='Penthouse exclusif', capacite=6),
    ]
    for t in types:
        db.session.add(t)
    db.session.flush()

    # Chambres
    chambres_data = [
        ('101', types[0], 1, 850, 28, 'Vue jardin', 'libre'),
        ('201', types[1], 2, 1400, 35, 'Vue ville', 'libre'),
        ('202', types[1], 2, 1400, 38, 'Vue panoramique', 'occupee'),
        ('301', types[2], 3, 2500, 55, 'Vue mer', 'libre'),
        ('401', types[3], 4, 4500, 90, 'Vue mer panoramique', 'libre'),
        ('501', types[4], 5, 9500, 200, 'Vue 360°', 'maintenance'),
    ]
    for num, typ, etage, prix, sup, vue, statut in chambres_data:
        db.session.add(Chambre(
            numero=num, type_id=typ.id, etage=etage,
            prix_nuit=prix, superficie=sup, vue=vue, statut=statut
        ))

    # Méthodes de paiement
    for nom, typ in [('Visa','carte'),('Mastercard','carte'),('Espèces','especes'),('Virement','virement')]:
        db.session.add(MethodePaiement(nom=nom, type=typ))

    # Utilisateurs staff
    for nom, prenom, email, pwd, role in [
        ('Ben Youssef', 'Nader', 'admin@grandpalais.tn', 'admin123', 'admin'),
        ('Mansouri', 'Sarra', 'reception@grandpalais.tn', 'recep123', 'receptionniste'),
        ('Haddad', 'Karim', 'comptable@grandpalais.tn', 'compta123', 'comptable'),
    ]:
        db.session.add(Utilisateur(
            nom=nom, prenom=prenom, email=email,
            mot_de_passe=bcrypt.generate_password_hash(pwd).decode('utf-8'),
            role=role
        ))

    # Clients
    for nom, prenom, email, tel, nat in [
        ('Ben Salah', 'Aymen', 'aymen@email.tn', '+216 98 123 456', 'Tunisienne'),
        ('Dupont', 'Jean', 'jean@email.fr', '+33 6 12 34 56', 'Française'),
    ]:
        db.session.add(Client(nom=nom, prenom=prenom, email=email, telephone=tel, nationalite=nat))

    db.session.commit()
    print("✅ Données de démonstration insérées !")

# ============================================================
# LANCEMENT
# ============================================================

if __name__ == '__main__':
    with app.app_context():
        db.create_all()        # ✅ Crée les tables
        init_demo_data()       # ✅ Insère les données démo
        print("✅ Base de données SQLite prête !")
        print("🌐 Serveur : http://localhost:5000")
        print("📋 Comptes : admin@grandpalais.tn / admin123")

    app.run(debug=True, host='0.0.0.0', port=5000)  # ✅ Indentation correcte — EN DEHORS du with