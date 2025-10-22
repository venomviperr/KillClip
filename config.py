class Config:
    # Discord settings
    MAX_FILE_SIZE = 1024 * 1024 * 1024  # 1 GB max input file size (increased)
    MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100 MB max upload size (Discord's actual limit)
    
    # Video processing settings
    FRAME_SKIP = 3  # Process every 3rd frame for better performance
    MIN_KILL_INTERVAL = 4.0  # Minimum seconds between detected kills to avoid duplicates
    
    # Clip settings
    CLIP_BEFORE = 5.0  # Seconds before kill to include in clip
    CLIP_AFTER = 3.0   # Seconds after kill to include in clip
    
    # Kill detection thresholds
    YELLOW_THRESHOLD = 0.005  # Minimum ratio of yellow pixels to detect kill indicator (less sensitive)
    MIN_INDICATOR_AREA = 50   # Minimum area for kill indicator contours
    MAX_INDICATOR_AREA = 6000 # Maximum area for kill indicator contours
    
    # Text detection settings
    TEXT_THRESHOLD = 200      # Threshold for white text detection
    MIN_TEXT_RATIO = 0.01     # Minimum ratio of white pixels for text
    MAX_TEXT_RATIO = 0.3      # Maximum ratio of white pixels for text
    MIN_TEXT_AREA = 20        # Minimum area for text contours
    MIN_TEXT_SHAPES = 2       # Minimum number of text-like shapes to confirm kill
    
    # Score popup detection
    MIN_SCORE_AREA = 100      # Minimum area for score popup contours
    MAX_SCORE_AREA = 3000     # Maximum area for score popup contours
    
    # Supported video formats
    SUPPORTED_FORMATS = ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv', '.wmv']
    
    # Processing limits
    MAX_VIDEO_DURATION = 600  # Maximum video duration in seconds (10 minutes)
    MAX_CLIPS_PER_VIDEO = 20  # Maximum number of clips to generate per video
