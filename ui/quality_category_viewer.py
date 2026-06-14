import PySimpleGUI as sg
from pathlib import Path
from core.analyzer import ImageAnalyzer
from core.viewer import ImageViewer
import os

class QualityCategoryViewer:
    """Modal for viewing images grouped by quality issue."""
    
    def __init__(self, category_name: str, images: list, user_selections: dict):
        """
        Args:
            category_name: Name of the issue (e.g., "Blurry", "Dim Lighting")
            images: List of image analyses with that issue
            user_selections: Dict mapping image paths to keep/delete status
        """
        self.category_name = category_name
        self.images = images  # This is a reference - deletions will update the original list
        self.user_selections = user_selections
        self.selected_index = 0
        self.window = None
        self.deleted_count = 0  # Track deletions in this session
    
    def build_layout(self):
        """Create the modal layout."""
        if not self.images:
            return [[sg.Text('No images in this category.')]]
        
        current_img = self.images[self.selected_index]
        is_kept = self.user_selections.get(current_img['path'], False)
        
        # Load image
        img_obj = ImageViewer.load_image(current_img['path'], max_width=500, max_height=350)
        img_bytes = ImageViewer.get_image_bytes(img_obj) if img_obj else None
        
        layout = [
            [sg.Text(f'{self.category_name.upper()} - Viewer ({self.selected_index + 1}/{len(self.images)})', 
                    font=('Segoe UI', 14, 'bold'))],
            [sg.HorizontalSeparator()],
            
            # Image display
            [sg.Image(data=img_bytes, key='-IMAGE-', size=(500, 350))] if img_bytes else 
            [sg.Text('Could not load image', key='-IMAGE-')],
            
            [sg.HorizontalSeparator()],
            
            # Metadata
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
                    [sg.Text(f"Color: {current_img['color']:.0f}", font=('Segoe UI', 10))],
                    [sg.Text(f"Tilt: {current_img['tilt_angle']:.1f}°", font=('Segoe UI', 10))],
                    [sg.Text(f"Face: {'Yes' if current_img['face'] else 'No'}", font=('Segoe UI', 10))],
                ])
            ],
            
            # Issues
            [sg.HorizontalSeparator()],
            [sg.Text('Issues in this image:', font=('Segoe UI', 10, 'bold'))],
            [sg.Multiline(
                '\n'.join(ImageAnalyzer.get_quality_issues(current_img)) or 'This image has the selected issue.',
                size=(70, 3),
                disabled=True,
                background_color='#1e3a5f',
                text_color='white',
                key='-ISSUES-'
            )],
            
            # Action buttons
            [sg.HorizontalSeparator()],
            [
                sg.Column([
                    [sg.Text(f'Status: {"✓ KEEP" if is_kept else "DELETE"}', 
                            font=('Segoe UI', 12, 'bold'),
                            text_color='green' if is_kept else 'red',
                            key='-STATUS-')],
                    [sg.Button('Toggle: Keep/Delete', size=(20, 1), key='-TOGGLE-')],
                    [sg.Button('Delete Now', size=(20, 1), button_color=('white', 'red'), key='-DELETE-NOW-')],
                ], vertical_alignment='center'),
                sg.Column([
                    [sg.Button('◀ Previous', size=(12, 1), key='-PREV-', disabled=(self.selected_index == 0))],
                    [sg.Button('Next ▶', size=(12, 1), key='-NEXT-', disabled=(self.selected_index == len(self.images) - 1))],
                ], vertical_alignment='center'),
                sg.Column([
                    [sg.Text(f'{self.selected_index + 1} / {len(self.images)}', 
                            font=('Segoe UI', 10), justification='center')],
                    [sg.Slider(range=(0, len(self.images) - 1), default_value=self.selected_index,
                             orientation='h', size=(20, 15), key='-SLIDER-', 
                             enable_events=True)],
                ], vertical_alignment='center')
            ],
            
            [sg.HorizontalSeparator()],
            [sg.Text(f'Deleted in this session: {self.deleted_count}', key='-DELETED-COUNT-', 
                    font=('Segoe UI', 10), text_color='orange')],
            [sg.Button('Close Viewer', size=(20, 1), key='-CLOSE-')],
        ]
        
        return layout
    
    def update_display(self):
        """Update image and metadata."""
        if not self.images:
            return
        
        current_img = self.images[self.selected_index]
        is_kept = self.user_selections.get(current_img['path'], False)
        
        img_obj = ImageViewer.load_image(current_img['path'], max_width=500, max_height=350)
        img_bytes = ImageViewer.get_image_bytes(img_obj) if img_obj else None
        
        if img_bytes:
            self.window['-IMAGE-'].update(data=img_bytes)
        
        self.window['-ISSUES-'].update('\n'.join(ImageAnalyzer.get_quality_issues(current_img)) or 'No other issues')
        
        status_text = f'{"✓ KEEP" if is_kept else "DELETE"}'
        status_color = 'green' if is_kept else 'red'
        self.window['-STATUS-'].update(status_text, text_color=status_color)
        
        self.window['-SLIDER-'].update(self.selected_index)
        self.window['-PREV-'].update(disabled=(self.selected_index == 0))
        self.window['-NEXT-'].update(disabled=(self.selected_index == len(self.images) - 1))
        self.window['-DELETED-COUNT-'].update(f'Deleted in this session: {self.deleted_count}')
    
    def toggle_keep_delete(self):
        """Toggle current image."""
        if not self.images:
            return
        
        current_img = self.images[self.selected_index]
        self.user_selections[current_img['path']] = not self.user_selections.get(current_img['path'], False)
        self.update_display()
    
    def delete_current_image(self):
        """Delete current image from disk and remove from list."""
        if not self.images:
            sg.popup_error('No image to delete.')
            return
        
        current_img = self.images[self.selected_index]
        filename = Path(current_img['path']).name
        
        # Confirm deletion
        confirm = sg.popup_yes_no(
            f'Delete this image?\n\n{filename}\n\n⚠ This cannot be undone!',
            title='Confirm Delete',
            button_color=('white', 'red')
        )
        
        if confirm != 'Yes':
            return
        
        # Try to delete the file
        try:
            os.remove(current_img['path'])
            self.deleted_count += 1
            
            # Remove from user_selections
            if current_img['path'] in self.user_selections:
                del self.user_selections[current_img['path']]
            
            # Remove from images list
            self.images.pop(self.selected_index)
            
            # Adjust selected index if needed
            if self.selected_index >= len(self.images) and self.selected_index > 0:
                self.selected_index -= 1
            
            if not self.images:
                # All images deleted
                sg.popup_ok('All images in this category have been deleted!', title='Category Empty')
                self.window['-CLOSE-'].click()
            else:
                # Update display with next image
                self.update_display()
                sg.popup_ok(f'{filename} deleted successfully!', title='Deleted')
        
        except PermissionError:
            sg.popup_error(f'Permission denied. Cannot delete {filename}', title='Error')
        except Exception as e:
            sg.popup_error(f'Error deleting file: {str(e)}', title='Error')
    
    def run(self):
        """Run the modal."""
        self.window = sg.Window(
            f'Quality Category Viewer - {self.category_name}',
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
            
            elif event == '-DELETE-NOW-':
                self.delete_current_image()
            
            elif event == '-PREV-':
                if self.selected_index > 0:
                    self.selected_index -= 1
                    self.update_display()
            
            elif event == '-NEXT-':
                if self.selected_index < len(self.images) - 1:
                    self.selected_index += 1
                    self.update_display()
            
            elif event == '-SLIDER-':
                self.selected_index = int(values['-SLIDER-'])
                self.update_display()
        
        self.window.close()
        return self.user_selections