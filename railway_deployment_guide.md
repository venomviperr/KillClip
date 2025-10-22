# Railway.app Deployment Guide

Your Discord Gaming Clip Bot is ready for Railway deployment with complete authentication system.

## 📋 Pre-Deployment Checklist

All these files are already prepared in your project:
- ✅ `main.py` - Bot entry point
- ✅ `web_dashboard.py` - Web interface with auth
- ✅ `models.py` - Database models
- ✅ `bot.py`, `video_processor.py`, `kill_detector.py`, `config.py`, `utils.py`
- ✅ `templates/` - HTML templates for web interface
- ✅ `Procfile` - Railway process configuration
- ✅ `railway.json` - Railway deployment settings
- ✅ `nixpacks.toml` - Build configuration with FFmpeg

## 🚀 Railway Deployment Steps

### Step 1: Create GitHub Repository
1. Create a new repository on GitHub
2. Upload all your project files
3. Ensure all files listed above are included

### Step 2: Deploy to Railway
1. Go to [Railway.app](https://railway.app)
2. Sign up/login with GitHub
3. Click "New Project" → "Deploy from GitHub repo"
4. Select your repository
5. Railway will automatically detect the configuration

### Step 3: Add Environment Variables
In Railway dashboard, add these environment variables:

**Required:**
- `DISCORD_BOT_TOKEN` - Your Discord bot token
- `SECRET_KEY` - Random secret for Flask sessions (generate a secure one)

**Database (Auto-provided by Railway):**
- Railway will automatically create and configure PostgreSQL
- Database URL will be set automatically

### Step 4: Configure Services

Railway will create two services:

**Service 1: Discord Bot**
- Runs: `python main.py`
- Handles Discord interactions

**Service 2: Web Dashboard** 
- Runs: `python web_dashboard.py`
- Provides web interface on port 5000

## 🔧 Railway Configuration Files

### Procfile
```
web: python web_dashboard.py
worker: python main.py
```

### railway.json
```json
{
  "build": {
    "builder": "NIXPACKS"
  },
  "deploy": {
    "startCommand": "python web_dashboard.py",
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```

### nixpacks.toml
```toml
[phases.setup]
nixPkgs = ['python39', 'ffmpeg']

[phases.install]
cmds = ['pip install discord.py==2.5.2 opencv-python==4.11.0.86 numpy==2.3.1 aiohttp==3.12.13 psutil==7.0.0 flask==3.1.1 flask-sqlalchemy==3.1.1 flask-login bcrypt psycopg2-binary']

[start]
cmd = 'python web_dashboard.py'
```

## 🌐 After Deployment

### Accessing Your Application
- **Web Interface**: `https://your-app-name.railway.app`
- **Discord Bot**: Will be running 24/7 in Discord servers

### Default Admin Login
- Username: `admin`
- Password: Will be generated and shown in Railway logs
- Check deployment logs for the admin password

### Features Available
- **Admin Dashboard**: Full bot control via web
- **Member Portal**: Video upload and clip download
- **Discord Bot**: Automatic video processing in Discord
- **Database**: PostgreSQL with user management

## 💡 Post-Deployment Tips

1. **Change Admin Password**: Login and change the default password immediately
2. **Monitor Logs**: Check Railway logs for any issues
3. **Database**: Railway handles PostgreSQL automatically
4. **Scaling**: Railway will auto-scale based on usage
5. **Custom Domain**: Available in Railway settings

## 🔧 Troubleshooting

**If Discord Bot Doesn't Start:**
- Check `DISCORD_BOT_TOKEN` environment variable
- Verify bot permissions in Discord Developer Portal

**If Web Interface Doesn't Load:**
- Check Railway logs for errors
- Ensure PostgreSQL database is connected

**If Video Processing Fails:**
- FFmpeg is included in nixpacks.toml
- Check file size limits in Railway settings

## 💰 Railway Free Tier

- $5/month in free credits
- Sufficient for most Discord bots
- Auto-scaling and 24/7 uptime
- PostgreSQL database included

Your bot will be live at a Railway URL and accessible worldwide!