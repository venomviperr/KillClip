# Discord Gaming Clip Bot

## Overview

This is a Discord bot designed to automatically detect kills in gaming videos and create highlight clips. The bot monitors Discord messages for video attachments, processes them using computer vision techniques to identify kill moments, and generates shortened clips containing the action.

The system uses OpenCV for video processing and kill detection, Discord.py for bot functionality, and FFmpeg for video clipping operations.

## System Architecture

The application follows a modular architecture with clear separation of concerns:

- **Bot Layer**: Handles Discord interactions and message processing
- **Video Processing Layer**: Manages video analysis and clip generation
- **Kill Detection Layer**: Uses computer vision to identify gaming kills
- **Configuration Layer**: Centralizes all system parameters
- **Utility Layer**: Provides common helper functions

The architecture is event-driven, responding to Discord message events containing video attachments.

## Key Components

### Discord Bot (`bot.py`)
- **Purpose**: Main bot interface handling Discord events and commands
- **Key Features**: Message monitoring, video attachment detection, user interaction
- **Design Choice**: Uses discord.py with command extensions for scalability

### Video Processor (`video_processor.py`)
- **Purpose**: Orchestrates video analysis and clip creation
- **Key Features**: Video validation, kill detection coordination, clip generation
- **Design Choice**: Async processing to handle large videos without blocking Discord operations

### Kill Detector (`kill_detector.py`)
- **Purpose**: Computer vision analysis to identify kill indicators
- **Key Features**: HSV color space detection, region of interest analysis, yellow indicator detection
- **Design Choice**: Multiple ROI regions to support different game UIs, HSV color space for robust color detection

### Configuration (`config.py`)
- **Purpose**: Centralized configuration management
- **Key Features**: File size limits, processing parameters, detection thresholds
- **Design Choice**: Class-based configuration for easy modification and testing

### Utilities (`utils.py`)
- **Purpose**: Common helper functions for file management and formatting
- **Key Features**: Temp file cleanup, timestamp formatting, file validation
- **Design Choice**: Separate utility module to avoid code duplication

## Data Flow

1. **Message Reception**: Bot receives Discord message with video attachment
2. **Video Download**: Attachment is downloaded to temporary storage
3. **Video Validation**: File is validated for format and size constraints
4. **Kill Detection**: Video is analyzed frame-by-frame for kill indicators
5. **Timestamp Collection**: Kill moments are recorded with precise timestamps
6. **Clip Generation**: Individual clips are created around each kill moment
7. **Upload & Cleanup**: Clips are uploaded to Discord and temporary files are cleaned

## External Dependencies

### Core Libraries
- **discord.py**: Discord bot API integration
- **OpenCV (cv2)**: Computer vision and video processing
- **numpy**: Numerical operations for image processing
- **aiohttp**: Async HTTP operations for file downloads

### System Dependencies
- **FFmpeg**: Video encoding and clipping operations
- **Python 3.8+**: Runtime environment

### Optional Dependencies
- **tempfile**: Temporary file management
- **subprocess**: External process execution
- **asyncio**: Asynchronous operation support

## Deployment Strategy

The application is designed for Replit deployment with the following considerations:

### Environment Setup
- Python 3.11 runtime with Replit modules
- FFmpeg automatically installed via Nix packages
- PostgreSQL database automatically configured
- Discord bot token provided via Replit secrets

### Resource Requirements
- CPU-intensive due to video processing
- Temporary storage for video files (up to 1GB input, 100MB output)
- PostgreSQL database for user management and video tracking
- Parallel workflows for bot and web dashboard

### Deployment Options
- **Replit Deployments**: Professional hosting with custom domains and 24/7 uptime
- **Replit Development**: Current setup with webview access
- **Auto-scaling**: Available through Replit Deployments

## User Preferences

Preferred communication style: Simple, everyday language.

## Changelog

- October 05, 2025: Added channel locking feature - admins can restrict bot to specific channels using !killclip command
- July 02, 2025: Fixed duplicate clip issue - enhanced kill detection logic and increased minimum interval to 4 seconds
- July 02, 2025: Improved database connection handling to prevent SSL timeout errors
- July 02, 2025: Added complete authentication system with admin/member roles and web-based video upload
- July 02, 2025: Created PostgreSQL database for user management and video tracking
- July 02, 2025: Built member portal for video uploads with ZIP download functionality
- July 02, 2025: Implemented admin dashboard for remote bot control
- July 02, 2025: Removed upload size limits - increased input limit to 1GB and output to 100MB
- July 02, 2025: Added purge command for message management  
- July 02, 2025: Enhanced kill detection with hitmarker support for Black Ops 6
- July 02, 2025: Installed FFmpeg and improved video processing capabilities
- July 01, 2025: Initial setup