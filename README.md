# Discord Gaming Clip Bot

A Discord bot that automatically detects kills in gaming videos and creates highlight clips using computer vision.

## Features

- **Automatic Kill Detection**: Uses computer vision to detect kills in gaming videos
- **Multiple Detection Methods**: 
  - Yellow point indicators (+100, +50, etc.)
  - Hitmarkers (white, red, yellow)
  - Score popups and text indicators
- **Auto Clipping**: Creates 8-second clips (5 seconds before + 3 seconds after each kill)
- **Game Support**: Optimized for Call of Duty (Black Ops 6, Modern Warfare, Warzone)
- **Message Management**: Purge command for cleaning up channels

## Commands

- `!clip` - Manually process an attached video
- `!purge [number]` - Delete specified number of messages (requires permissions)
- `!help_clip` - Show help information

## Usage

1. Upload a gaming video to any Discord channel
2. The bot automatically processes it and posts kill clips
3. Use commands for manual control

## Deployment

### Railway (Free Hosting)

1. Fork this repository
2. Create account at [Railway.app](https://railway.app)
3. Connect your GitHub repository
4. Set environment variable: `DISCORD_BOT_TOKEN`
5. Deploy!

### Environment Variables

- `DISCORD_BOT_TOKEN` - Your Discord bot token (required)

## Local Development

1. Install Python 3.9+
2. Install FFmpeg
3. Install dependencies: `pip install -r requirements.txt`
4. Set environment variable: `DISCORD_BOT_TOKEN`
5. Run: `python main.py`

## Bot Permissions

The bot needs these Discord permissions:
- Read Messages
- Send Messages
- Attach Files
- Manage Messages (for purge command)

## Supported Video Formats

- MP4, AVI, MOV, MKV, WebM, FLV, WMV
- Maximum file size: 100MB
- Maximum video duration: 10 minutes