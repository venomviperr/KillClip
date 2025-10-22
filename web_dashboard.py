from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session, send_file
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import threading
import asyncio
import os
import logging
import time
import zipfile
import tempfile
from datetime import datetime
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash
from bot import DiscordClippingBot
from video_processor import VideoProcessor
import psutil
from models import db, User, VideoUpload, ProcessingJob, init_db

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', os.urandom(24))
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_pre_ping': True,
    'pool_recycle': 300,
    'connect_args': {
        'connect_timeout': 10,
        'sslmode': 'prefer'
    }
}
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024 * 1024  # 1GB max file size

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Global variables to track bot status
bot_instance = None
bot_thread = None
bot_status = {
    'running': False,
    'connected': False,
    'guilds': 0,
    'start_time': None,
    'last_activity': None,
    'processed_videos': 0,
    'created_clips': 0
}

# Statistics tracking
stats = {
    'total_videos_processed': 0,
    'total_clips_created': 0,
    'uptime_seconds': 0,
    'memory_usage': 0,
    'cpu_usage': 0
}

def run_bot():
    """Run the Discord bot in a separate thread"""
    global bot_instance, bot_status
    try:
        bot_instance = DiscordClippingBot()
        bot_status['running'] = True
        bot_status['start_time'] = datetime.now()
        
        # Run the bot
        bot_instance.run()
        
    except Exception as e:
        logging.error(f"Bot error: {e}")
        bot_status['running'] = False
        bot_status['connected'] = False

def update_system_stats():
    """Update system statistics"""
    global stats
    try:
        process = psutil.Process()
        stats['memory_usage'] = int(process.memory_info().rss / 1024 / 1024)  # MB
        stats['cpu_usage'] = int(process.cpu_percent()) if process.cpu_percent() else 0
        
        if bot_status['start_time']:
            stats['uptime_seconds'] = (datetime.now() - bot_status['start_time']).total_seconds()
    except:
        pass

# Authentication routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if current_user.is_authenticated:
        if current_user.is_admin():
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('member_dashboard'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            flash('Logged in successfully!', 'success')
            
            # Redirect based on role
            if user.is_admin():
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('member_dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Registration page for new members"""
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        # Validation
        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return render_template('register.html')
        
        # Create new user
        user = User(username=username, email=email, password=password, role='member')
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    """Logout current user"""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/')
def index():
    """Landing page - redirect based on authentication"""
    if current_user.is_authenticated:
        if current_user.is_admin():
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('member_dashboard'))
    return redirect(url_for('login'))

@app.route('/admin')
@login_required
def admin_dashboard():
    """Admin dashboard with bot controls"""
    if not current_user.is_admin():
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('member_dashboard'))
    
    update_system_stats()
    return render_template('admin_dashboard.html', 
                         bot_status=bot_status, 
                         stats=stats)

@app.route('/member')
@login_required
def member_dashboard():
    """Member dashboard for video uploads"""
    user_uploads = VideoUpload.query.filter_by(user_id=current_user.id).order_by(VideoUpload.upload_time.desc()).all()
    return render_template('member_dashboard.html', uploads=user_uploads)

@app.route('/api/status')
def api_status():
    """API endpoint for bot status"""
    update_system_stats()
    return jsonify({
        'bot_status': bot_status,
        'stats': stats,
        'system': {
            'memory_total': psutil.virtual_memory().total / 1024 / 1024 / 1024,  # GB
            'memory_available': psutil.virtual_memory().available / 1024 / 1024 / 1024,  # GB
            'cpu_count': psutil.cpu_count()
        }
    })

# Video upload routes
@app.route('/upload', methods=['POST'])
@login_required
def upload_video():
    """Handle video upload for processing"""
    if 'video' not in request.files:
        flash('No video file selected', 'error')
        return redirect(url_for('member_dashboard'))
    
    file = request.files['video']
    if file.filename == '':
        flash('No video file selected', 'error')
        return redirect(url_for('member_dashboard'))
    
    if file and file.filename:
        # Secure filename
        filename = secure_filename(file.filename) if file.filename else 'unknown.mp4'
        
        # Create upload directory if it doesn't exist
        upload_dir = 'uploads'
        os.makedirs(upload_dir, exist_ok=True)
        
        # Save file with unique name
        file_path = os.path.join(upload_dir, f"{current_user.id}_{int(time.time())}_{filename}")
        file.save(file_path)
        
        # Create database record
        video_upload = VideoUpload()
        video_upload.user_id = current_user.id
        video_upload.filename = file_path
        video_upload.original_filename = filename
        video_upload.file_size = os.path.getsize(file_path)
        video_upload.processing_status = 'pending'
        
        db.session.add(video_upload)
        db.session.commit()
        
        # Start background processing
        process_video_background(video_upload.id)
        
        flash('Video uploaded successfully! Processing started.', 'success')
        return redirect(url_for('member_dashboard'))

@app.route('/download/<int:upload_id>')
@login_required
def download_clips(upload_id):
    """Download clips as zip file"""
    upload = VideoUpload.query.get_or_404(upload_id)
    
    # Check if user owns this upload
    if upload.user_id != current_user.id:
        flash('Access denied', 'error')
        return redirect(url_for('member_dashboard'))
    
    if upload.clips_zip_path and os.path.exists(upload.clips_zip_path):
        return send_file(upload.clips_zip_path, as_attachment=True, 
                        download_name=f"{upload.original_filename}_clips.zip")
    else:
        flash('Clips not available for download', 'error')
        return redirect(url_for('member_dashboard'))

def process_video_background(upload_id):
    """Process video in background thread"""
    def process():
        upload = VideoUpload.query.get(upload_id)
        if not upload:
            return
        
        try:
            upload.processing_status = 'processing'
            db.session.commit()
            
            # Process video using existing video processor
            processor = VideoProcessor()
            clips = asyncio.run(processor.process_video(upload.filename))
            
            if clips:
                # Create zip file with clips
                zip_path = create_clips_zip(clips, upload.original_filename, upload.id)
                
                upload.clips_count = len(clips)
                upload.clips_zip_path = zip_path
                upload.processing_status = 'completed'
                upload.processing_log = f"Successfully created {len(clips)} clips"
            else:
                upload.processing_status = 'failed'
                upload.processing_log = "No kills detected in video"
            
            db.session.commit()
            
            # Clean up temporary clip files
            for clip_path in clips:
                try:
                    os.remove(clip_path)
                except:
                    pass
                    
        except Exception as e:
            upload.processing_status = 'failed'
            upload.processing_log = str(e)
            db.session.commit()
    
    thread = threading.Thread(target=process, daemon=True)
    thread.start()

def create_clips_zip(clip_paths, original_filename, upload_id):
    """Create zip file containing all clips"""
    zip_dir = 'clips_zips'
    os.makedirs(zip_dir, exist_ok=True)
    
    base_name = os.path.splitext(original_filename)[0]
    zip_path = os.path.join(zip_dir, f"{upload_id}_{base_name}_clips.zip")
    
    with zipfile.ZipFile(zip_path, 'w') as zip_file:
        for i, clip_path in enumerate(clip_paths, 1):
            if os.path.exists(clip_path):
                clip_name = f"{base_name}_kill_{i}.mp4"
                zip_file.write(clip_path, clip_name)
    
    return zip_path

# Admin-only API routes
@app.route('/api/start', methods=['POST'])
@login_required
def start_bot():
    """Start the Discord bot - Admin only"""
    if not current_user.is_admin():
        return jsonify({'success': False, 'message': 'Admin access required'})
    
    global bot_thread, bot_status
    
    if bot_status['running']:
        return jsonify({'success': False, 'message': 'Bot is already running'})
    
    try:
        bot_thread = threading.Thread(target=run_bot, daemon=True)
        bot_thread.start()
        
        # Wait a moment for the bot to initialize
        time.sleep(2)
        
        return jsonify({'success': True, 'message': 'Bot started successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Failed to start bot: {str(e)}'})

@app.route('/api/stop', methods=['POST'])
def stop_bot():
    """Stop the Discord bot"""
    global bot_instance, bot_status
    
    if not bot_status['running']:
        return jsonify({'success': False, 'message': 'Bot is not running'})
    
    try:
        if bot_instance and hasattr(bot_instance, 'bot'):
            asyncio.run_coroutine_threadsafe(bot_instance.bot.close(), bot_instance.bot.loop)
        
        bot_status['running'] = False
        bot_status['connected'] = False
        bot_status['guilds'] = 0
        
        return jsonify({'success': True, 'message': 'Bot stopped successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Failed to stop bot: {str(e)}'})

@app.route('/api/restart', methods=['POST'])
def restart_bot():
    """Restart the Discord bot"""
    stop_result = stop_bot()
    if stop_result.json['success']:
        time.sleep(3)  # Wait for clean shutdown
        return start_bot()
    else:
        return stop_result

@app.route('/logs')
def logs():
    """View bot logs"""
    try:
        # Read recent log entries (last 100 lines)
        log_lines = []
        try:
            with open('bot.log', 'r') as f:
                log_lines = f.readlines()[-100:]
        except FileNotFoundError:
            log_lines = ['No log file found yet.']
        
        return render_template('logs.html', logs=log_lines)
    except Exception as e:
        return f"Error reading logs: {str(e)}"

@app.route('/config')
def config():
    """Configuration page"""
    return render_template('config.html')

@app.route('/api/config', methods=['GET', 'POST'])
def api_config():
    """Handle configuration updates"""
    if request.method == 'GET':
        # Return current configuration
        from config import Config
        return jsonify({
            'MAX_FILE_SIZE': Config.MAX_FILE_SIZE,
            'CLIP_BEFORE': Config.CLIP_BEFORE,
            'CLIP_AFTER': Config.CLIP_AFTER,
            'YELLOW_THRESHOLD': Config.YELLOW_THRESHOLD,
            'FRAME_SKIP': Config.FRAME_SKIP,
            'MIN_KILL_INTERVAL': Config.MIN_KILL_INTERVAL
        })
    
    elif request.method == 'POST':
        # Update configuration (this would require restarting the bot)
        return jsonify({'success': True, 'message': 'Configuration updated (restart required)'})

if __name__ == '__main__':
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('bot.log'),
            logging.StreamHandler()
        ]
    )
    
    # Initialize database and create default admin
    admin_password = init_db(app)
    if admin_password:
        print(f"=== SAVE THESE ADMIN CREDENTIALS ===")
        print(f"Admin Username: admin")
        print(f"Admin Password: {admin_password}")
        print(f"Please change this password after first login!")
        print(f"====================================")
    
    # Start the web dashboard
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)