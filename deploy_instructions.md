# Free Deployment Instructions

Your Discord bot is ready to deploy on **Railway** - a 100% free hosting platform perfect for Discord bots.

## Option 1: Railway (Recommended - 100% Free)

### Step 1: Prepare Repository
1. Create a GitHub repository
2. Upload all your bot files to it
3. Make sure these files are included:
   - `main.py`, `bot.py`, `video_processor.py`, `kill_detector.py`, `config.py`, `utils.py`
   - `Procfile`, `railway.json`, `nixpacks.toml`

### Step 2: Deploy on Railway
1. Go to [Railway.app](https://railway.app)
2. Sign up with GitHub (free)
3. Click "New Project" → "Deploy from GitHub repo"
4. Select your repository
5. Add environment variable:
   - Name: `DISCORD_BOT_TOKEN`
   - Value: Your Discord bot token
6. Click "Deploy"

**Railway Free Tier:**
- $5/month in credits (free)
- Perfect for Discord bots
- Automatic deployments
- 24/7 uptime

## Option 2: Alternative Free Platforms

### Render (Free)
1. Go to [Render.com](https://render.com)
2. Connect GitHub repository
3. Choose "Background Worker"
4. Set build command: `pip install discord.py opencv-python numpy aiohttp psutil`
5. Set start command: `python main.py`
6. Add environment variable: `DISCORD_BOT_TOKEN`

### Heroku (Limited Free)
1. Create Heroku account
2. Install Heroku CLI
3. Run commands:
```bash
heroku create your-bot-name
heroku config:set DISCORD_BOT_TOKEN=your_token_here
git push heroku main
```

## What Each File Does

- `Procfile` - Tells hosting platforms how to run your bot
- `railway.json` - Railway-specific configuration
- `nixpacks.toml` - Ensures FFmpeg is installed for video processing
- `README.md` - Documentation for your repository

## Environment Variables Needed

Only one environment variable is required:
- `DISCORD_BOT_TOKEN` - Your Discord bot token from Discord Developer Portal

## After Deployment

1. Your bot will be online 24/7
2. It will automatically process videos uploaded to Discord
3. No need to keep your computer running
4. The bot will restart automatically if there are any issues

Choose Railway for the best free hosting experience!