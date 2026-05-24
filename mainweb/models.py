from app import db, login_manager
from flask_login import UserMixin
from datetime import datetime, timezone

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(60), unique=True, nullable=False)
    password = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), default='user')

class Hardware(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False) # CPU, GPU, Motherboard, RAM, SSD, PSU, Case, Cooling
    price = db.Column(db.Float, nullable=False)
    url = db.Column(db.String(500), nullable=True)
    description = db.Column(db.Text, nullable=True)
    last_updated = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    socket = db.Column(db.String(50), nullable=True)      
    power_w = db.Column(db.Integer, nullable=True)       
    color = db.Column(db.String(50), nullable=True)         

class SavedBuild(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    total_price = db.Column(db.Float, nullable=False)
    bottleneck_score = db.Column(db.Float, nullable=True)
    date_saved = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    cpu_id = db.Column(db.Integer, db.ForeignKey('hardware.id'), nullable=True)
    gpu_id = db.Column(db.Integer, db.ForeignKey('hardware.id'), nullable=True)