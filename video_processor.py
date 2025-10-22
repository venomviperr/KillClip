import cv2
import numpy as np
import asyncio
import tempfile
import subprocess
import os
import logging
from kill_detector import KillDetector
from config import Config

logger = logging.getLogger(__name__)

class VideoProcessor:
    def __init__(self):
        self.kill_detector = KillDetector()
    
    async def process_video(self, video_path):
        """Process video to detect kills and create clips."""
        try:
            # Validate video file
            if not os.path.exists(video_path):
                raise Exception("Video file not found")
            
            # Get video properties
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise Exception("Failed to open video file")
            
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = total_frames / fps
            
            logger.info(f"Processing video: {duration:.1f}s, {fps:.1f} FPS, {total_frames} frames")
            
            # Detect kills in the video
            kill_timestamps = await self.detect_kills(video_path, cap, fps)
            cap.release()
            
            if not kill_timestamps:
                return []
            
            logger.info(f"Found {len(kill_timestamps)} potential kills at: {kill_timestamps}")
            
            # Create clips for each detected kill
            clips = await self.create_clips(video_path, kill_timestamps, fps)
            
            return clips
            
        except Exception as e:
            logger.error(f"Error processing video: {e}")
            raise
    
    async def detect_kills(self, video_path, cap, fps):
        """Detect kill events in the video using computer vision."""
        kill_timestamps = []
        frame_count = 0
        
        # Process frames in chunks to avoid blocking
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Check for kill indicators every few frames to improve performance
            if frame_count % Config.FRAME_SKIP == 0:
                timestamp = frame_count / fps
                
                # Use kill detector to analyze frame
                if self.kill_detector.detect_kill_in_frame(frame):
                    # Avoid duplicate detections within a short time window
                    if not kill_timestamps or timestamp - kill_timestamps[-1] > Config.MIN_KILL_INTERVAL:
                        kill_timestamps.append(timestamp)
                        logger.info(f"Kill detected at {timestamp:.2f}s")
            
            frame_count += 1
            
            # Yield control occasionally to prevent blocking
            if frame_count % 100 == 0:
                await asyncio.sleep(0.001)
        
        return kill_timestamps
    
    async def create_clips(self, video_path, kill_timestamps, fps):
        """Create video clips around kill timestamps."""
        clips = []
        
        for i, timestamp in enumerate(kill_timestamps):
            try:
                # Calculate clip start and end times
                start_time = max(0, timestamp - Config.CLIP_BEFORE)
                end_time = timestamp + Config.CLIP_AFTER
                
                # Create temporary file for the clip
                with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as temp_file:
                    clip_path = temp_file.name
                
                # Use FFmpeg to extract the clip
                success = await self.extract_clip_with_ffmpeg(
                    video_path, clip_path, start_time, end_time
                )
                
                if success:
                    clips.append(clip_path)
                    logger.info(f"Created clip {i+1}: {start_time:.2f}s - {end_time:.2f}s")
                else:
                    logger.warning(f"Failed to create clip {i+1}")
                    
            except Exception as e:
                logger.error(f"Error creating clip {i+1}: {e}")
        
        return clips
    
    async def extract_clip_with_ffmpeg(self, input_path, output_path, start_time, duration_or_end):
        """Extract video clip using FFmpeg."""
        try:
            # Calculate duration if end time is provided
            if duration_or_end > start_time:
                duration = duration_or_end - start_time
            else:
                duration = Config.CLIP_BEFORE + Config.CLIP_AFTER
            
            # FFmpeg command to extract clip
            cmd = [
                'ffmpeg',
                '-y',  # Overwrite output file
                '-i', input_path,
                '-ss', str(start_time),
                '-t', str(duration),
                '-c', 'copy',  # Copy streams without re-encoding for speed
                '-avoid_negative_ts', 'make_zero',
                output_path
            ]
            
            # Run FFmpeg command
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                logger.error(f"FFmpeg error: {stderr.decode()}")
                return False
            
            # Check if output file was created and has content
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                return True
            else:
                logger.error("FFmpeg did not create output file")
                return False
                
        except Exception as e:
            logger.error(f"Error running FFmpeg: {e}")
            return False
    
    def get_video_info(self, video_path):
        """Get basic video information."""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return None
            
            info = {
                'fps': cap.get(cv2.CAP_PROP_FPS),
                'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            }
            
            info['duration'] = info['frame_count'] / info['fps']
            cap.release()
            
            return info
            
        except Exception as e:
            logger.error(f"Error getting video info: {e}")
            return None
