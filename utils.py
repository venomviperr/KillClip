import os
import logging
import tempfile
import shutil
from typing import List, Optional

logger = logging.getLogger(__name__)

def cleanup_temp_files(file_paths: List[str]) -> None:
    """Clean up temporary files safely."""
    for file_path in file_paths:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.debug(f"Cleaned up temporary file: {file_path}")
        except Exception as e:
            logger.warning(f"Failed to clean up {file_path}: {e}")

def format_timestamp(seconds: float) -> str:
    """Format seconds into MM:SS format."""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"

def validate_video_file(file_path: str) -> bool:
    """Validate that the file exists and is a video file."""
    if not os.path.exists(file_path):
        return False
    
    if os.path.getsize(file_path) == 0:
        return False
    
    # Try to open with OpenCV to validate
    import cv2
    cap = cv2.VideoCapture(file_path)
    is_valid = cap.isOpened()
    cap.release()
    
    return is_valid

def create_temp_file(suffix: str = '.mp4') -> str:
    """Create a temporary file and return its path."""
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    temp_file.close()
    return temp_file.name

def get_safe_filename(filename: str) -> str:
    """Get a safe filename by removing/replacing invalid characters."""
    import re
    # Remove or replace characters that might cause issues
    safe_name = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Limit length
    if len(safe_name) > 100:
        name, ext = os.path.splitext(safe_name)
        safe_name = name[:95] + ext
    return safe_name

def check_ffmpeg_available() -> bool:
    """Check if FFmpeg is available on the system."""
    try:
        import subprocess
        result = subprocess.run(['ffmpeg', '-version'], 
                              capture_output=True, 
                              text=True, 
                              timeout=5)
        return result.returncode == 0
    except Exception:
        return False

def estimate_clip_size(original_size: int, clip_duration: float, total_duration: float) -> int:
    """Estimate the size of a clip based on the original video."""
    if total_duration <= 0:
        return original_size
    
    ratio = clip_duration / total_duration
    return int(original_size * ratio * 1.1)  # Add 10% buffer

class VideoInfo:
    """Class to hold video information."""
    def __init__(self, width: int, height: int, fps: float, duration: float, frame_count: int):
        self.width = width
        self.height = height
        self.fps = fps
        self.duration = duration
        self.frame_count = frame_count
    
    def __str__(self):
        return f"Video: {self.width}x{self.height}, {self.fps:.1f}fps, {format_timestamp(self.duration)}"

def get_video_info(video_path: str) -> Optional[VideoInfo]:
    """Get comprehensive video information."""
    try:
        import cv2
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            return None
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0
        
        cap.release()
        
        return VideoInfo(width, height, fps, duration, frame_count)
        
    except Exception as e:
        logger.error(f"Error getting video info: {e}")
        return None

def log_system_info():
    """Log system information for debugging."""
    import platform
    import psutil
    
    logger.info(f"System: {platform.system()} {platform.release()}")
    logger.info(f"Python: {platform.python_version()}")
    logger.info(f"CPU: {psutil.cpu_count()} cores")
    logger.info(f"Memory: {psutil.virtual_memory().total / (1024**3):.1f} GB")
    logger.info(f"FFmpeg available: {check_ffmpeg_available()}")
