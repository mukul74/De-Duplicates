import cv2
from PIL import Image
import io

class ImageViewer:
    """Handle image display and thumbnail generation."""
    
    @staticmethod
    def load_image(image_path: str, max_width: int = 600, max_height: int = 400) -> bytes:
        """
        Load image and resize for display.
        Returns PIL Image object.
        """
        try:
            img = Image.open(image_path)
            img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
            return img
        except:
            return None
    
    @staticmethod
    def generate_thumbnail(image_path: str, thumb_width: int = 120, thumb_height: int = 120) -> bytes:
        """
        Generate thumbnail for grid display.
        Returns PIL Image object.
        """
        try:
            img = Image.open(image_path)
            img.thumbnail((thumb_width, thumb_height), Image.Resampling.LANCZOS)
            return img
        except:
            return None
    
    @staticmethod
    def get_image_bytes(pil_image) -> bytes:
        """Convert PIL image to bytes for PySimpleGUI."""
        try:
            with io.BytesIO() as output:
                pil_image.save(output, format="PNG")
                return output.getvalue()
        except:
            return None