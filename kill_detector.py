import cv2
import numpy as np
import logging
from config import Config

logger = logging.getLogger(__name__)

class KillDetector:
    def __init__(self):
        # Define color ranges for kill indicators (HSV color space)
        self.yellow_lower = np.array([20, 100, 100])  # Lower bound for yellow
        self.yellow_upper = np.array([30, 255, 255])  # Upper bound for yellow
        
        # Define regions of interest for kill indicators
        self.roi_regions = [
            # Top-right corner where kill indicators usually appear
            (0.7, 0.0, 0.3, 0.3),  # (x_ratio, y_ratio, width_ratio, height_ratio)
            # Center-right for some games
            (0.6, 0.4, 0.4, 0.2),
            # Top-center for some games
            (0.3, 0.0, 0.4, 0.2),
        ]
    
    def detect_kill_in_frame(self, frame):
        """Detect kill indicators in a single frame."""
        try:
            if frame is None or frame.size == 0:
                return False
            
            height, width = frame.shape[:2]
            
            # Convert frame to HSV color space for better color detection
            hsv_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            # Check center area for hitmarkers (Black Ops 6 specific)
            center_roi = frame[int(height*0.4):int(height*0.6), int(width*0.4):int(width*0.6)]
            hitmarker_detected = self.detect_hitmarker(center_roi)
            
            # Count positive indicators across all regions
            positive_indicators = 0
            
            # Check each region of interest
            for roi in self.roi_regions:
                x_start = int(roi[0] * width)
                y_start = int(roi[1] * height)
                roi_width = int(roi[2] * width)
                roi_height = int(roi[3] * height)
                
                # Extract region of interest
                roi_hsv = hsv_frame[y_start:y_start+roi_height, x_start:x_start+roi_width]
                roi_bgr = frame[y_start:y_start+roi_height, x_start:x_start+roi_width]
                
                if roi_hsv.size == 0:
                    continue
                
                # Count different types of indicators
                if self.detect_yellow_indicator(roi_hsv):
                    positive_indicators += 1
                
                if self.detect_text_indicator(roi_bgr):
                    positive_indicators += 1
                
                if self.detect_score_popup(roi_bgr):
                    positive_indicators += 1
            
            # Require stronger evidence: either hitmarker + 1 other indicator, or 2+ indicators
            if hitmarker_detected and positive_indicators >= 1:
                return True
            elif positive_indicators >= 2:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error detecting kill in frame: {e}")
            return False
    
    def detect_yellow_indicator(self, roi_hsv):
        """Detect yellow kill indicators (points, medals, etc.)."""
        try:
            # Create mask for yellow colors
            yellow_mask = cv2.inRange(roi_hsv, self.yellow_lower, self.yellow_upper)
            
            # Count yellow pixels
            yellow_pixels = cv2.countNonZero(yellow_mask)
            total_pixels = roi_hsv.shape[0] * roi_hsv.shape[1]
            
            if total_pixels == 0:
                return False
            
            yellow_ratio = yellow_pixels / total_pixels
            
            # Check if yellow ratio exceeds threshold
            if yellow_ratio > Config.YELLOW_THRESHOLD:
                # Additional validation: check for connected components
                contours, _ = cv2.findContours(yellow_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                # Look for reasonably sized yellow regions
                for contour in contours:
                    area = cv2.contourArea(contour)
                    if Config.MIN_INDICATOR_AREA < area < Config.MAX_INDICATOR_AREA:
                        return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error detecting yellow indicator: {e}")
            return False
    
    def detect_text_indicator(self, roi_bgr):
        """Detect text-based kill indicators (white text like +100, +50, etc.)."""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
            
            # Apply threshold to get white text
            _, binary = cv2.threshold(gray, Config.TEXT_THRESHOLD, 255, cv2.THRESH_BINARY)
            
            # Count white pixels (potential text)
            white_pixels = cv2.countNonZero(binary)
            total_pixels = gray.shape[0] * gray.shape[1]
            
            if total_pixels == 0:
                return False
            
            white_ratio = white_pixels / total_pixels
            
            # Check if white text ratio is significant but not too high
            if Config.MIN_TEXT_RATIO < white_ratio < Config.MAX_TEXT_RATIO:
                # Additional validation: look for text-like shapes
                contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                text_like_shapes = 0
                for contour in contours:
                    area = cv2.contourArea(contour)
                    if area > Config.MIN_TEXT_AREA:
                        # Check aspect ratio for text-like shapes
                        x, y, w, h = cv2.boundingRect(contour)
                        aspect_ratio = w / h if h > 0 else 0
                        
                        if 0.2 < aspect_ratio < 5.0:  # Reasonable aspect ratio for text
                            text_like_shapes += 1
                
                # Return True if we found multiple text-like shapes
                return text_like_shapes >= Config.MIN_TEXT_SHAPES
            
            return False
            
        except Exception as e:
            logger.error(f"Error detecting text indicator: {e}")
            return False
    
    def detect_score_popup(self, roi_bgr):
        """Detect score popups that appear after kills."""
        try:
            # Convert to HSV for better color detection
            hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
            
            # Define color ranges for score popups (usually yellow/orange)
            score_lower = np.array([10, 100, 100])
            score_upper = np.array([40, 255, 255])
            
            # Create mask for score colors
            score_mask = cv2.inRange(hsv, score_lower, score_upper)
            
            # Apply morphological operations to clean up the mask
            kernel = np.ones((3, 3), np.uint8)
            score_mask = cv2.morphologyEx(score_mask, cv2.MORPH_CLOSE, kernel)
            
            # Find contours
            contours, _ = cv2.findContours(score_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Look for score-like shapes
            for contour in contours:
                area = cv2.contourArea(contour)
                if Config.MIN_SCORE_AREA < area < Config.MAX_SCORE_AREA:
                    # Check if the shape is roughly rectangular (like a score popup)
                    x, y, w, h = cv2.boundingRect(contour)
                    aspect_ratio = w / h if h > 0 else 0
                    
                    if 1.5 < aspect_ratio < 4.0:  # Score popups are usually wider than tall
                        return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error detecting score popup: {e}")
            return False
    
    def detect_hitmarker(self, roi_bgr):
        """Detect hitmarkers that appear when getting kills."""
        try:
            if roi_bgr.size == 0:
                return False
                
            # Convert to different color spaces for better detection
            gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
            hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
            
            # Detect white/bright hitmarkers
            _, white_thresh = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
            white_pixels = cv2.countNonZero(white_thresh)
            
            # Detect red hitmarkers (common in BO6)
            red_lower1 = np.array([0, 50, 50])
            red_upper1 = np.array([10, 255, 255])
            red_lower2 = np.array([170, 50, 50])
            red_upper2 = np.array([180, 255, 255])
            red_mask1 = cv2.inRange(hsv, red_lower1, red_upper1)
            red_mask2 = cv2.inRange(hsv, red_lower2, red_upper2)
            red_mask = cv2.bitwise_or(red_mask1, red_mask2)
            red_pixels = cv2.countNonZero(red_mask)
            
            # Detect yellow hitmarkers
            yellow_mask = cv2.inRange(hsv, self.yellow_lower, self.yellow_upper)
            yellow_pixels = cv2.countNonZero(yellow_mask)
            
            total_pixels = roi_bgr.shape[0] * roi_bgr.shape[1]
            if total_pixels == 0:
                return False
            
            # Check for significant colored pixels (hitmarker indicators)
            white_ratio = white_pixels / total_pixels
            red_ratio = red_pixels / total_pixels
            yellow_ratio = yellow_pixels / total_pixels
            
            # Hitmarker detection thresholds
            if white_ratio > 0.02 or red_ratio > 0.01 or yellow_ratio > 0.01:
                # Apply edge detection to find hitmarker shapes
                edges = cv2.Canny(gray, 30, 100)
                
                # Look for cross-like patterns using contours
                contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                for contour in contours:
                    area = cv2.contourArea(contour)
                    if 10 < area < 200:  # Hitmarker size range
                        # Check if contour has cross-like properties
                        x, y, w, h = cv2.boundingRect(contour)
                        aspect_ratio = w / h if h > 0 else 0
                        
                        # Hitmarkers are usually roughly square or slightly rectangular
                        if 0.5 < aspect_ratio < 2.0:
                            return True
                
                # Also check for line intersections (traditional method)
                lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=15, minLineLength=8, maxLineGap=3)
                
                if lines is not None and len(lines) >= 2:
                    # Check if we have intersecting lines (hitmarker pattern)
                    for i in range(len(lines)):
                        for j in range(i+1, len(lines)):
                            line1 = lines[i][0]
                            line2 = lines[j][0]
                            
                            if self.lines_intersect(line1, line2):
                                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error detecting hitmarker: {e}")
            return False
    
    def lines_intersect(self, line1, line2):
        """Check if two lines intersect."""
        try:
            x1, y1, x2, y2 = line1
            x3, y3, x4, y4 = line2
            
            # Calculate intersection point
            denom = (x1-x2)*(y3-y4) - (y1-y2)*(x3-x4)
            if abs(denom) < 1e-10:
                return False  # Lines are parallel
            
            t = ((x1-x3)*(y3-y4) - (y1-y3)*(x3-x4)) / denom
            u = -((x1-x2)*(y1-y3) - (y1-y2)*(x1-x3)) / denom
            
            # Check if intersection is within both line segments
            return 0 <= t <= 1 and 0 <= u <= 1
            
        except Exception:
            return False
