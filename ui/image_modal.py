import PySimpleGUI as sg
from pathlib import Path
from core.analyzer import ImageAnalyzer
from core.viewer import ImageViewer
import os

class ImageViewerModal:
    """Modal window for viewing and selecting images."""
    
    def __init__(self, group_images: list, user_selections: dict, group_number: int):
        """
        Args:
            group_images: List of image analyses (dicts with 'path', 'sharpness', etc.)
            user_selections: Dict mapping image paths to keep/delete status
            group_number: Group ID for display
        """
        self.group_images = group_images
        self.user_selections = user_selections
        self.group_number = group_number
        
        # Sort by quality
        self.ranked_images = sorted(
            group_images,
            key=lambda x: ImageAnalyzer.compute_score(x),
            reverse=True
        )
        
        self.selected_index = 0
        self.window = None
    
    def build_layout(self):
        """Create the modal layout."""
        # Get current image
        current_img = self.ranked_images[self.selected_index]
        is_kept = self.user_selections.get(current_img['path'], False)
        
        # Try to load thumbnail
        img_obj = ImageViewer.load_image(current_img['path'], max_width=600, max_height=400)
        img_bytes = ImageViewer.get_image_bytes(img_obj) if img_obj else None
        
        layout = [
            [sg.Text(f'GROUP {self.group_number} - Image Viewer ({self.selected_index + 1}/{len(self.ranked_images)})', 
                    font=('Segoe UI', 14, 'bold'))],
            [sg.HorizontalSeparator()],
            
            # Image display
            [sg.Image(data=img_bytes, key='-IMAGE-', size=(600, 400))] if img_bytes else 
            [sg.Text('Could not load image', key='-IMAGE-', size=(600, 20))],
            
            [sg.HorizontalSeparator()],
            
            # Image metadata
            [
                sg.Column([
                    [sg.Text(f"Filename: {Path(current_img['path']).name}", font=('Segoe UI', 10))],
                    [sg.Text(f"Resolution: {current_img['width']}x{current_img['height']}", font=('Segoe UI', 10))],
                    [sg.Text(f"Size: {current_img['size_kb']}KB", font=('Segoe UI', 10))],
                    [sg.Text(f"Quality Score: {ImageAnalyzer.compute_score(current_img):.2f}", 
                            font=('Segoe UI', 10, 'bold'))],
                ]),
                sg.Column([
                    [sg.Text(f"Sharpness: {current_img['sharpness']:.0f}", font=('Segoe UI', 10))],
                    [sg.Text(f"Color Vibrancy: {current_img['color']:.0f}", font=('Segoe UI', 10))],
                    [sg.Text(f"Face Detected: {'Yes' if current_img['face'] else 'No'}", font=('Segoe UI', 10))],
                    [sg.Text(f"Tilt: {current_img['tilt_angle']:.1f}°", font=('Segoe UI', 10))],
                ])
            ],
            
            # Quality issues
            [sg.HorizontalSeparator()],
            [sg.Text('Quality Issues:', font=('Segoe UI', 10, 'bold'))],
            [sg.Multiline(
                '\n'.join(ImageAnalyzer.get_quality_issues(current_img)) or 'No issues detected',
                size=(70, 4),
                disabled=True,
                background_color='#1e3a5f',
                text_color='white',
                key='-ISSUES-'
            )],
            
            # Keep/Delete toggle
            [sg.HorizontalSeparator()],
            [
                sg.Column([
                    [sg.Text(f'Status: {"✓ KEEP" if is_kept else "DELETE"}', 
                            font=('Segoe UI', 12, 'bold'),
                            text_color='green' if is_kept else 'red',
                            key='-STATUS-')],
                    [sg.Button('Toggle: Keep/Delete', size=(20, 1), key='-TOGGLE-')],
                ], vertical_alignment='center'),
                sg.Column([
                    [sg.Button('◀ Previous', size=(12, 1), key='-PREV-', disabled=(self.selected_index == 0))],
                    [sg.Button('Next ▶', size=(12, 1), key='-NEXT-', disabled=(self.selected_index == len(self.ranked_images) - 1))],
                ], vertical_alignment='center'),
                sg.Column([
                    [sg.Text(f'{self.selected_index + 1} / {len(self.ranked_images)}', 
                            font=('Segoe UI', 10), justification='center')],
                    [sg.Slider(range=(0, len(self.ranked_images) - 1), default_value=self.selected_index,
                             orientation='h', size=(20, 15), key='-SLIDER-', 
                             enable_events=True)],
                ], vertical_alignment='center')
            ],
            
            [sg.HorizontalSeparator()],
            [
                sg.Button('Close Viewer', size=(20, 1), key='-CLOSE-'),
            ]
        ]
        
        return layout
    
    def update_display(self):
        """Update the image and metadata display."""
        current_img = self.ranked_images[self.selected_index]
        is_kept = self.user_selections.get(current_img['path'], False)
        
        # Load and display image
        img_obj = ImageViewer.load_image(current_img['path'], max_width=600, max_height=400)
        img_bytes = ImageViewer.get_image_bytes(img_obj) if img_obj else None
        
        if img_bytes:
            self.window['-IMAGE-'].update(data=img_bytes)
        
        # Update metadata
        self.window['-ISSUES-'].update('\n'.join(ImageAnalyzer.get_quality_issues(current_img)) or 'No issues detected')
        
        # Update status
        status_text = f'{"✓ KEEP" if is_kept else "DELETE"}'
        status_color = 'green' if is_kept else 'red'
        self.window['-STATUS-'].update(status_text, text_color=status_color)
        
        # Update slider
        self.window['-SLIDER-'].update(self.selected_index)
        
        # Update navigation buttons
        self.window['-PREV-'].update(disabled=(self.selected_index == 0))
        self.window['-NEXT-'].update(disabled=(self.selected_index == len(self.ranked_images) - 1))
    
    def toggle_keep_delete(self):
        """Toggle current image between keep and delete."""
        current_img = self.ranked_images[self.selected_index]
        self.user_selections[current_img['path']] = not self.user_selections.get(current_img['path'], False)
        self.update_display()
    
    def run(self):
        """Run the modal window."""
        self.window = sg.Window(
            f'Image Viewer - Group {self.group_number}',
            self.build_layout(),
            modal=True,
            finalize=True,
            size=(750, 800)
        )
        
        while True:
            event, values = self.window.read()
            
            if event == sg.WINDOW_CLOSED or event == '-CLOSE-':
                break
            
            elif event == '-TOGGLE-':
                self.toggle_keep_delete()
            
            elif event == '-PREV-':
                if self.selected_index > 0:
                    self.selected_index -= 1
                    self.update_display()
            
            elif event == '-NEXT-':
                if self.selected_index < len(self.ranked_images) - 1:
                    self.selected_index += 1
                    self.update_display()
            
            elif event == '-SLIDER-':
                self.selected_index = int(values['-SLIDER-'])
                self.update_display()
        
        self.window.close()
        return self.user_selections