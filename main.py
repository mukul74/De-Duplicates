import PySimpleGUI as sg
from pathlib import Path
from core.analyzer import ImageAnalyzer
from core.duplicates import DuplicateFinder
from ui.image_modal import ImageViewerModal
from ui.quality_category_viewer import QualityCategoryViewer
import threading
import os
import time

sg.theme('DarkBlue3')
sg.set_options(font=('Segoe UI', 10))

class ImageDedupApp:
    
    def __init__(self):
        self.folder_path = None
        self.images = []
        self.analyses = []
        self.duplicate_groups = {}
        self.user_selections = {}
        self.window = None
        self.analysis_complete = False
        
        # Quality category images (for sidebar)
        self.blurry_images = []
        self.motion_blur_images = []
        self.low_light_images = []
        self.overexposed_images = []
        self.tilted_images = []
    
    def scan_folder(self, folder_path: str):
        """Recursively find all images."""
        IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp', '.tiff'}
        images = []
        
        for file_path in Path(folder_path).rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in IMAGE_EXTS:
                images.append(str(file_path))
        
        return images
    
    def analyze_images_threaded(self, images: list):
        """Run analysis in background thread."""
        def worker():
            self.analyses = []
            total = len(images)
            
            for idx, img_path in enumerate(images):
                analysis = ImageAnalyzer.analyze(img_path)
                if analysis:
                    self.analyses.append(analysis)
                
                progress = int((idx + 1) / total * 100)
                self.window.write_event_value('-PROGRESS-UPDATE-', progress)
                time.sleep(0.01)
            
            # Categorize by quality issues
            self.categorize_by_quality()
            
            self.duplicate_groups = DuplicateFinder.find_groups(self.analyses)
            self.analysis_complete = True
            self.window.write_event_value('-ANALYSIS-DONE-', None)
        
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
    
    def categorize_by_quality(self):
        """Separate images into quality categories."""
        self.blurry_images = [img for img in self.analyses if img['sharpness'] < 100]
        self.motion_blur_images = [img for img in self.analyses if img['motion_blur']]
        self.low_light_images = [img for img in self.analyses if img['low_light']]
        self.overexposed_images = [img for img in self.analyses if img['overexposed']]
        self.tilted_images = [img for img in self.analyses if img['is_tilted']]
    
    def build_layout(self):
        """Create UI layout with sidebar."""
        layout = [
            [sg.Text('Image Deduplication Tool', font=('Segoe UI', 16, 'bold'))],
            [sg.HorizontalSeparator()],
            
            # Folder selection
            [
                sg.Text('Folder:', size=(10, 1)),
                sg.InputText(size=(50, 1), key='-FOLDER-', readonly=True),
                sg.FolderBrowse(button_text='Browse'),
            ],
            [sg.Button('Scan Folder', size=(15, 1)), sg.Button('Exit', size=(15, 1))],
            
            # Progress
            [sg.ProgressBar(100, size=(65, 20), key='-PROGRESS-', visible=False)],
            [sg.Text('', key='-STATUS-', text_color='white', size=(70, 1))],
            
            [sg.HorizontalSeparator()],
            
            # Main content: Sidebar + Results
            [
                # Sidebar
                sg.Column([
                    [sg.Text('Quality Categories', font=('Segoe UI', 11, 'bold'))],
                    [sg.Button('Blurry Images', size=(18, 1), key='-CAT-BLURRY-')],
                    [sg.Text('', key='-COUNT-BLURRY-', font=('Segoe UI', 9), text_color='gray')],
                    
                    [sg.Button('Motion Blur', size=(18, 1), key='-CAT-MOTION-')],
                    [sg.Text('', key='-COUNT-MOTION-', font=('Segoe UI', 9), text_color='gray')],
                    
                    [sg.Button('Dim Lighting', size=(18, 1), key='-CAT-LOWLIGHT-')],
                    [sg.Text('', key='-COUNT-LOWLIGHT-', font=('Segoe UI', 9), text_color='gray')],
                    
                    [sg.Button('Overexposed', size=(18, 1), key='-CAT-OVEREXP-')],
                    [sg.Text('', key='-COUNT-OVEREXP-', font=('Segoe UI', 9), text_color='gray')],
                    
                    [sg.Button('Tilted Images', size=(18, 1), key='-CAT-TILTED-')],
                    [sg.Text('', key='-COUNT-TILTED-', font=('Segoe UI', 9), text_color='gray')],
                    
                    [sg.HorizontalSeparator()],
                    
                    [sg.Button('Duplicates', size=(18, 1), key='-CAT-DUPLICATES-')],
                    [sg.Text('', key='-COUNT-DUPLICATES-', font=('Segoe UI', 9), text_color='gray')],
                ], vertical_alignment='top', size=(180, 400)),
                
                # Results area
                sg.Column([
                    [sg.Text('Duplicate Groups Found: 0', key='-COUNT-', font=('Segoe UI', 12, 'bold'))],
                    [
                        sg.Multiline(
                            size=(65, 30),
                            key='-RESULTS-',
                            disabled=True,
                            background_color='#1e3a5f',
                            text_color='white'
                        )
                    ],
                ], vertical_alignment='top'),
            ],
            
            [sg.HorizontalSeparator()],
            
            # Action buttons
            [
                sg.Button('Select All Keep', size=(18, 1), disabled=True, key='-SELECT-ALL-'),
                sg.Button('Select All Delete', size=(18, 1), disabled=True, key='-SELECT-DELETE-'),
                sg.Button('Review & Delete', size=(18, 1), disabled=True, key='-DELETE-'),
            ],
        ]
        return layout
    
    def update_sidebar_counts(self):
        """Update category counts in sidebar."""
        self.window['-COUNT-BLURRY-'].update(f'  {len(self.blurry_images)} images')
        self.window['-COUNT-MOTION-'].update(f'  {len(self.motion_blur_images)} images')
        self.window['-COUNT-LOWLIGHT-'].update(f'  {len(self.low_light_images)} images')
        self.window['-COUNT-OVEREXP-'].update(f'  {len(self.overexposed_images)} images')
        self.window['-COUNT-TILTED-'].update(f'  {len(self.tilted_images)} images')
        self.window['-COUNT-DUPLICATES-'].update(f'  {len(self.duplicate_groups)} groups')
    
    def display_duplicates_interactive(self):
        """Show quality analysis for ALL images."""
        
        output = []
        output.append("="*100)
        output.append("IMAGE QUALITY ANALYSIS")
        output.append("="*100)
        output.append("")
        
        all_images = self.analyses
        
        if not all_images:
            self.window['-RESULTS-'].update('No images found in folder!')
            return
        
        blurry_count = len(self.blurry_images)
        motion_blur_count = len(self.motion_blur_images)
        low_light_count = len(self.low_light_images)
        overexposed_count = len(self.overexposed_images)
        tilted_count = len(self.tilted_images)
        total_images = len(all_images)
        
        output.append("QUALITY SUMMARY (All Images in Folder):")
        output.append("-" * 100)
        output.append(f"  Total images scanned: {total_images}")
        output.append("")
        output.append("  CRITICAL ISSUES:")
        output.append(f"    🔴 Blurry/Low sharpness: {blurry_count} images ({blurry_count*100//total_images}%)")
        output.append(f"    🔴 Motion blur detected: {motion_blur_count} images ({motion_blur_count*100//total_images}%)")
        output.append("")
        output.append("  WARNINGS:")
        output.append(f"    🟡 Dim/Low light: {low_light_count} images ({low_light_count*100//total_images}%)")
        output.append(f"    🟡 Overexposed/Blown highlights: {overexposed_count} images ({overexposed_count*100//total_images}%)")
        output.append(f"    🟡 Tilted/Not horizontal: {tilted_count} images ({tilted_count*100//total_images}%)")
        output.append("")
        output.append("="*100)
        output.append("")
        output.append("💡 TIP: Click category buttons on the left to view images with specific issues")
        output.append("")
        
        if self.duplicate_groups:
            output.append("="*100)
            output.append("DUPLICATE GROUPS:")
            output.append("-" * 100)
            output.append("")
            
            group_idx = 0
            for phash, images in self.duplicate_groups.items():
                group_idx += 1
                output.append(f"GROUP {group_idx} ({len(images)} images)")
                output.append("-" * 100)
                
                ranked = sorted(
                    images,
                    key=lambda x: ImageAnalyzer.compute_score(x),
                    reverse=True
                )
                
                for rank, img in enumerate(ranked, 1):
                    score = ImageAnalyzer.compute_score(img)
                    filename = Path(img['path']).name
                    
                    if img['path'] not in self.user_selections:
                        self.user_selections[img['path']] = (rank == 1)
                    
                    is_selected = self.user_selections[img['path']]
                    checkbox_str = "[✓ KEEP]" if is_selected else "[ DELETE]"
                    recommendation = "(BEST)" if rank == 1 else ""
                    
                    output.append(
                        f"{checkbox_str} [{rank}] {filename} | "
                        f"{img['width']}x{img['height']} | Score:{score:.2f} {recommendation}"
                    )
                    
                    issues = ImageAnalyzer.get_quality_issues(img)
                    if issues:
                        output.append(f"         ⚠️ {' | '.join(issues)}")
                    
                    output.append(f"         Path: {img['path']}")
                    output.append("")
            
            output.append("="*100)
        else:
            output.append("ℹ️ NO DUPLICATES FOUND - All images are unique")
            output.append("="*100)
        
        self.window['-RESULTS-'].update('\n'.join(output))
        self.window['-COUNT-'].update(
            f'Total: {total_images} | Blurry: {blurry_count} | Motion: {motion_blur_count} | '
            f'Dim: {low_light_count} | Over: {overexposed_count} | Tilted: {tilted_count}'
        )
        
        # Update sidebar
        self.update_sidebar_counts()
        
        # Enable buttons if duplicates exist
        if self.duplicate_groups:
            self.window['-SELECT-ALL-'].update(disabled=False)
            self.window['-SELECT-DELETE-'].update(disabled=False)
            self.window['-DELETE-'].update(disabled=False)
    
    def open_category_viewer(self, category_name: str, images: list):
        """Open viewer for a quality category."""
        if not images:
            sg.popup_info(f'No images with {category_name.lower()} found.', title='No Images')
            return
        
        viewer = QualityCategoryViewer(category_name, images, self.user_selections)
        viewer.run()
        # Refresh display
        self.display_duplicates_interactive()
    
    def select_all_keep(self):
        """Mark all images as KEEP."""
        for img_path in self.user_selections.keys():
            self.user_selections[img_path] = True
        self.display_duplicates_interactive()
        sg.popup_ok('All images marked as KEEP.', title='Selection Updated')
    
    def select_all_delete(self):
        """Mark all images EXCEPT the best in each group as DELETE."""
        for group_images in self.duplicate_groups.values():
            ranked = sorted(
                group_images,
                key=lambda x: ImageAnalyzer.compute_score(x),
                reverse=True
            )
            for img in ranked:
                self.user_selections[img['path']] = (img == ranked[0])
        
        self.display_duplicates_interactive()
        sg.popup_ok('Duplicates marked for deletion.', title='Selection Updated')
    
    def review_and_delete(self):
        """Show confirmation and delete."""
        files_to_delete = [path for path, keep in self.user_selections.items() if not keep]
        
        if not files_to_delete:
            sg.popup_info('No files marked for deletion.', title='Nothing to Delete')
            return
        
        confirm_layout = [
            [sg.Text('CONFIRM DELETION', font=('Segoe UI', 14, 'bold'), text_color='red')],
            [sg.HorizontalSeparator()],
            [sg.Text(f'Delete {len(files_to_delete)} files?', font=('Segoe UI', 11, 'bold'))],
            [sg.Multiline(
                '\n'.join([f"  • {Path(p).name}" for p in files_to_delete[:20]]),
                size=(70, 10),
                disabled=True
            )],
            [sg.Text('⚠ CANNOT BE UNDONE!', text_color='red', font=('Segoe UI', 11, 'bold'))],
            [sg.HorizontalSeparator()],
            [
                sg.Button('YES, Delete', button_color=('white', 'red'), size=(15, 1), key='-YES-'),
                sg.Button('NO, Cancel', button_color=('black', 'lightgray'), size=(15, 1), key='-NO-'),
            ],
        ]
        
        confirm_window = sg.Window('Confirm', confirm_layout, modal=True, finalize=True)
        
        while True:
            event, _ = confirm_window.read()
            
            if event == '-YES-':
                deleted_count = 0
                for file_path in files_to_delete:
                    try:
                        os.remove(file_path)
                        deleted_count += 1
                    except:
                        pass
                
                confirm_window.close()
                sg.popup_ok(f'Deleted {deleted_count} files.', title='Done')
                break
            
            elif event in ('-NO-', sg.WINDOW_CLOSED):
                confirm_window.close()
                break
    
    def run(self):
        """Main event loop."""
        self.window = sg.Window('Image Dedup Tool', self.build_layout(), finalize=True)
        
        while True:
            event, values = self.window.read(timeout=100)
            
            if event in (sg.WINDOW_CLOSED, 'Exit'):
                break
            
            elif event == 'Scan Folder':
                folder = values['-FOLDER-']
                if not folder:
                    sg.popup_error('Select a folder.')
                    continue
                
                self.folder_path = folder
                self.images = self.scan_folder(folder)
                
                if not self.images:
                    sg.popup_info(f'No images in {folder}')
                    continue
                
                self.analysis_complete = False
                self.window['-STATUS-'].update(f'Scanning {len(self.images)} images...')
                self.window['-PROGRESS-'].update(visible=True, current_count=0)
                self.analyze_images_threaded(self.images)
            
            elif event == '-PROGRESS-UPDATE-':
                progress = values['-PROGRESS-UPDATE-']
                self.window['-PROGRESS-'].update(progress)
                self.window['-STATUS-'].update(f'Analyzing... {progress}%')
            
            elif event == '-ANALYSIS-DONE-':
                self.window['-PROGRESS-'].update(visible=False)
                self.window['-STATUS-'].update('Complete!')
                self.display_duplicates_interactive()
            
            elif event == '-CAT-BLURRY-':
                self.open_category_viewer('Blurry Images', self.blurry_images)
            
            elif event == '-CAT-MOTION-':
                self.open_category_viewer('Motion Blur', self.motion_blur_images)
            
            elif event == '-CAT-LOWLIGHT-':
                self.open_category_viewer('Dim Lighting', self.low_light_images)
            
            elif event == '-CAT-OVEREXP-':
                self.open_category_viewer('Overexposed', self.overexposed_images)
            
            elif event == '-CAT-TILTED-':
                self.open_category_viewer('Tilted Images', self.tilted_images)
            
            elif event == '-CAT-DUPLICATES-':
                if self.duplicate_groups:
                    sg.popup_ok('Duplicate groups shown in main results area.', title='View Duplicates')
                else:
                    sg.popup_info('No duplicates found.', title='No Duplicates')
            
            elif event == '-SELECT-ALL-':
                self.select_all_keep()
            
            elif event == '-SELECT-DELETE-':
                self.select_all_delete()
            
            elif event == '-DELETE-':
                self.review_and_delete()
        
        self.window.close()

if __name__ == '__main__':
    app = ImageDedupApp()
    app.run()