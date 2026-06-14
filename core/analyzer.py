import cv2
import numpy as np
from PIL import Image
import imagehash
from pathlib import Path
import logging

logging.basicConfig(level=logging.WARNING)

class ImageAnalyzer:
    """Enhanced image quality metrics including blur, motion blur, lighting, and orientation."""
    
    @staticmethod
    def compute_phash(image_path: str) -> str:
        """Perceptual hash for duplicate detection."""
        try:
            img = Image.open(image_path)
            return str(imagehash.phash(img))
        except:
            return None
    
    @staticmethod
    def compute_sharpness(image_path: str) -> float:
        """Laplacian variance (0-1000+, higher = sharper)."""
        try:
            img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
            if img is None:
                return 0.0
            return float(cv2.Laplacian(img, cv2.CV_64F).var())
        except:
            return 0.0
    
    @staticmethod
    def compute_color_vibrancy(image_path: str) -> float:
        """RGB std dev (0-255, higher = more color)."""
        try:
            img = cv2.imread(image_path)
            if img is None:
                return 0.0
            return float(np.std(img))
        except:
            return 0.0
    
    @staticmethod
    def has_face(image_path: str) -> bool:
        """Haar cascade face detection."""
        try:
            cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            )
            img = cv2.imread(image_path)
            if img is None:
                return False
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = cascade.detectMultiScale(gray, 1.1, 5, minSize=(30, 30))
            return len(faces) > 0
        except:
            return False
    
    @staticmethod
    def get_dimensions(image_path: str) -> tuple:
        """Image width x height."""
        try:
            img = Image.open(image_path)
            return img.size
        except:
            return (0, 0)
    
    @staticmethod
    def detect_motion_blur(image_path: str) -> bool:
        """Detect motion blur using edge detection.
        Returns True if motion blur detected."""
        try:
            img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
            if img is None:
                return False
            
            # Detect edges using Canny
            edges = cv2.Canny(img, 100, 200)
            
            # Motion blur creates directional streaks
            # Use morphological operations to detect line patterns
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 1))
            dilated = cv2.dilate(edges, kernel, iterations=2)
            horizontal_lines = cv2.countNonZero(dilated)
            
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 15))
            dilated = cv2.dilate(edges, kernel, iterations=2)
            vertical_lines = cv2.countNonZero(dilated)
            
            # If significant directional lines exist, likely motion blur
            total_edges = cv2.countNonZero(edges)
            if total_edges > 100:
                directional_ratio = (horizontal_lines + vertical_lines) / (2.0 * total_edges)
                return directional_ratio > 0.3
            return False
        except:
            return False
    
    @staticmethod
    def detect_low_light(image_path: str) -> bool:
        """Detect if image is captured in low light.
        Returns True if dim lighting detected."""
        try:
            img = cv2.imread(image_path)
            if img is None:
                return False
            
            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # Check mean brightness
            mean_brightness = np.mean(gray)
            
            # If mean brightness < 80 (on 0-255 scale), it's dim
            return mean_brightness < 80
        except:
            return False
    
    @staticmethod
    def detect_overexposure(image_path: str) -> bool:
        """Detect if image is overexposed (blown highlights).
        Returns True if overexposed."""
        try:
            img = cv2.imread(image_path)
            if img is None:
                return False
            
            # Count near-white pixels
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            white_pixels = np.sum(gray > 240)
            total_pixels = gray.shape[0] * gray.shape[1]
            
            # If >10% of image is near-white, it's overexposed
            return (white_pixels / total_pixels) > 0.10
        except:
            return False
    
    @staticmethod
    def detect_tilt(image_path: str) -> float:
        """
        Detect image tilt/rotation angle.
        Returns angle in degrees (-90 to 90). 
        Values close to 0 mean horizontal, values near ±90 mean tilted.
        """
        try:
            img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
            if img is None:
                return 0.0
            
            # Detect edges
            edges = cv2.Canny(img, 100, 200)
            
            # Use Hough Line Transform
            lines = cv2.HoughLines(edges, 1, np.pi/180, 100)
            
            if lines is None or len(lines) == 0:
                return 0.0
            
            # Extract angles from lines
            angles = [line[0][1] * 180 / np.pi - 90 for line in lines[:20]]  # First 20 lines
            
            # Average angle (relative to horizontal)
            avg_angle = np.mean(angles) if angles else 0.0
            
            # Normalize to -45 to 45 range
            if avg_angle > 45:
                avg_angle -= 90
            elif avg_angle < -45:
                avg_angle += 90
            
            return float(avg_angle)
        except:
            return 0.0
    
    @staticmethod
    def is_tilted(image_path: str, threshold: float = 10.0) -> bool:
        """Check if image is significantly tilted.
        Returns True if tilt angle > threshold."""
        angle = ImageAnalyzer.detect_tilt(image_path)
        return abs(angle) > threshold
    
    @staticmethod
    def analyze(image_path: str) -> dict:
        """Full analysis of one image."""
        try:
            size = Path(image_path).stat().st_size
            width, height = ImageAnalyzer.get_dimensions(image_path)
            
            return {
                'path': image_path,
                'phash': ImageAnalyzer.compute_phash(image_path),
                'sharpness': ImageAnalyzer.compute_sharpness(image_path),
                'color': ImageAnalyzer.compute_color_vibrancy(image_path),
                'face': ImageAnalyzer.has_face(image_path),
                'width': width,
                'height': height,
                'size_kb': size // 1024,
                # New quality metrics
                'motion_blur': ImageAnalyzer.detect_motion_blur(image_path),
                'low_light': ImageAnalyzer.detect_low_light(image_path),
                'overexposed': ImageAnalyzer.detect_overexposure(image_path),
                'tilt_angle': ImageAnalyzer.detect_tilt(image_path),
                'is_tilted': ImageAnalyzer.is_tilted(image_path),
            }
        except Exception as e:
            return None
    
    @staticmethod
    def compute_score(analysis: dict) -> float:
        """Quality score for ranking (0-1)."""
        if not analysis:
            return 0.0
        
        # Base scoring
        sharpness_norm = min(analysis['sharpness'] / 500.0, 1.0)
        color_norm = min(analysis['color'] / 255.0, 1.0)
        face_bonus = 1.0 if analysis['face'] else 0.0
        
        # Quality penalties
        motion_blur_penalty = 0.3 if analysis['motion_blur'] else 0.0
        low_light_penalty = 0.2 if analysis['low_light'] else 0.0
        overexposed_penalty = 0.25 if analysis['overexposed'] else 0.0
        tilt_penalty = (abs(analysis['tilt_angle']) / 90.0) * 0.15 if analysis['is_tilted'] else 0.0
        
        # Weighted: sharpness 50%, color 30%, face 20%
        base_score = (sharpness_norm * 0.5) + (color_norm * 0.3) + (face_bonus * 0.2)
        
        # Apply penalties
        total_penalty = motion_blur_penalty + low_light_penalty + overexposed_penalty + tilt_penalty
        final_score = max(0.0, base_score - total_penalty)
        
        return float(final_score)
    
    @staticmethod
    def get_quality_issues(analysis: dict) -> list:
        """Return list of quality issues found in image."""
        issues = []
        
        if analysis['motion_blur']:
            issues.append('Motion blur detected')
        if analysis['low_light']:
            issues.append('Dim lighting')
        if analysis['overexposed']:
            issues.append('Overexposed')
        if analysis['is_tilted']:
            issues.append(f'Tilted ({analysis["tilt_angle"]:.1f}°)')
        if analysis['sharpness'] < 100:
            issues.append('Blurry')
        
        return issues