from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

db = SQLAlchemy()

class User(UserMixin, db.Model):
    """User model for authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='member')  # 'admin' or 'member'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationship with video uploads
    video_uploads = db.relationship('VideoUpload', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def __init__(self, username, email, password, role='member'):
        self.username = username
        self.email = email
        self.set_password(password)
        self.role = role
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if provided password matches hash"""
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        """Check if user is admin"""
        return self.role == 'admin'
    
    def is_member(self):
        """Check if user is member"""
        return self.role == 'member'
    
    def __repr__(self):
        return f'<User {self.username}>'

class VideoUpload(db.Model):
    """Model to track video uploads and processing"""
    __tablename__ = 'video_uploads'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)  # in bytes
    upload_time = db.Column(db.DateTime, default=datetime.utcnow)
    processing_status = db.Column(db.String(20), default='pending')  # pending, processing, completed, failed
    clips_count = db.Column(db.Integer, default=0)
    clips_zip_path = db.Column(db.String(500))  # Path to the zip file containing clips
    processing_log = db.Column(db.Text)  # Store processing details/errors
    
    def __repr__(self):
        return f'<VideoUpload {self.original_filename} by {self.user_id}>'

class ProcessingJob(db.Model):
    """Model to track background processing jobs"""
    __tablename__ = 'processing_jobs'
    
    id = db.Column(db.Integer, primary_key=True)
    video_upload_id = db.Column(db.Integer, db.ForeignKey('video_uploads.id'), nullable=False)
    status = db.Column(db.String(20), default='queued')  # queued, processing, completed, failed
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    error_message = db.Column(db.Text)
    progress_percentage = db.Column(db.Integer, default=0)
    
    # Relationship
    video_upload = db.relationship('VideoUpload', backref='processing_jobs')
    
    def __repr__(self):
        return f'<ProcessingJob {self.id} - {self.status}>'

class GuildSettings(db.Model):
    """Model to store Discord guild/server settings"""
    __tablename__ = 'guild_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    guild_id = db.Column(db.String(50), unique=True, nullable=False)
    allowed_channel_id = db.Column(db.String(50))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<GuildSettings guild={self.guild_id} channel={self.allowed_channel_id}>'

def create_default_admin():
    """Create default admin user if none exists"""
    admin = User.query.filter_by(role='admin').first()
    if not admin:
        # Create default admin with secure random password
        import secrets
        import string
        
        # Generate secure random password
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        admin_password = ''.join(secrets.choice(alphabet) for i in range(16))
        
        default_admin = User(
            username='admin',
            email='admin@clipbot.local',
            password=admin_password,
            role='admin'
        )
        
        db.session.add(default_admin)
        db.session.commit()
        
        # Log the admin credentials (you should change this password immediately)
        print(f"=== DEFAULT ADMIN CREATED ===")
        print(f"Username: admin")
        print(f"Password: {admin_password}")
        print(f"Email: admin@clipbot.local")
        print(f"Please change this password immediately!")
        print(f"=============================")
        
        return admin_password
    return None

def init_db(app):
    """Initialize database with app context"""
    db.init_app(app)
    
    with app.app_context():
        db.create_all()
        admin_password = create_default_admin()
        return admin_password