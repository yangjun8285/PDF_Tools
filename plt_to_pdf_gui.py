"""
PLT to PDF Converter - GUI Application
User-friendly interface for converting HPGL/PLT files to PDF
"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import queue
import os
from gui_file_actions import add_unique_files, get_supported_input_files_from_folder, remove_indices
from gui_worker import normalize_output_folder, run_batch_conversion
from gui_layout import build_gui


class PLTtoPDFGUI:
    """GUI Application for PLT to PDF conversion"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("PLT to PDF Converter")
        self.root.geometry("800x600")
        
        # Queue for thread communication
        self.log_queue = queue.Queue()
        
        # File list
        self.selected_files = []
        
        # Create UI
        self.create_widgets()
        
        # Start log checker
        self.check_log_queue()
        
    def create_widgets(self):
        """Create GUI widgets"""
        build_gui(self)
        
    def add_files(self):
        """Add supported input files to the list"""
        files = filedialog.askopenfilenames(
            title="Select Supported Input Files",
            filetypes=[
                ("Supported Files", "*.pdf *.plt *.dxf *.dwg *.svg *.png *.jpg *.jpeg *.bmp *.tif *.tiff *.gif *.webp *.ai *.eps"),
                ("All Files", "*.*")
            ]
        )

        self.selected_files, _ = add_unique_files(self.selected_files, files)
        self.refresh_file_listbox()
        
        self.update_status(f"{len(self.selected_files)} file(s) selected")
    
    def add_folder(self):
        """Add all supported files from a folder"""
        folder = filedialog.askdirectory(title="Select Folder")
        
        if folder:
            input_files = get_supported_input_files_from_folder(folder)
            self.selected_files, added = add_unique_files(self.selected_files, input_files)
            self.refresh_file_listbox()
            
            self.update_status(f"Added {added} file(s) from folder. Total: {len(self.selected_files)}")
    
    def clear_files(self):
        """Clear the file list"""
        self.selected_files.clear()
        self.file_listbox.delete(0, tk.END)
        self.update_status("File list cleared")
    
    def remove_selected(self):
        """Remove selected items from the list"""
        selection = self.file_listbox.curselection()
        if selection:
            self.selected_files = remove_indices(self.selected_files, selection)
            self.refresh_file_listbox()
            self.update_status(f"{len(self.selected_files)} file(s) remaining")

    def refresh_file_listbox(self):
        """Sync listbox with selected files."""
        self.file_listbox.delete(0, tk.END)
        for file in self.selected_files:
            self.file_listbox.insert(tk.END, file)
    
    def browse_output_folder(self):
        """Browse for output folder"""
        folder = filedialog.askdirectory(title="Select Output Folder")
        if folder:
            self.output_folder_var.set(folder)
    
    def update_status(self, message):
        """Update status label"""
        self.status_var.set(message)
    
    def log(self, message):
        """Add message to log (thread-safe)"""
        self.log_queue.put(message)
    
    def check_log_queue(self):
        """Check for log messages from worker thread"""
        try:
            while True:
                message = self.log_queue.get_nowait()
                self.log_text.config(state='normal')
                self.log_text.insert(tk.END, message + '\n')
                self.log_text.see(tk.END)
                self.log_text.config(state='disabled')
        except queue.Empty:
            pass
        
        # Schedule next check
        self.root.after(100, self.check_log_queue)
    
    def start_conversion(self):
        """Start conversion in background thread"""
        self._start_conversion()

    def start_pdf_split_conversion(self):
        """Open split PDF popup and start split conversion from popup values."""
        split_popup = tk.Toplevel(self.root)
        split_popup.title("Split PDF Options")
        split_popup.geometry("360x170")
        split_popup.resizable(False, False)
        split_popup.transient(self.root)
        split_popup.grab_set()

        selected_page_size = self.page_size_var.get().upper()
        split_base_sizes = {'A0', 'A1', 'A2', 'A3', 'A4', 'LETTER'}
        if selected_page_size not in split_base_sizes:
            selected_page_size = 'LETTER'

        split_page_size_var = tk.StringVar(value=selected_page_size)
        split_overlap_var = tk.StringVar(value=self.overlap_var.get())

        frame = ttk.Frame(split_popup, padding="12")
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="Split Paper Size:").grid(row=0, column=0, sticky=tk.W, pady=(0, 8))
        ttk.Combobox(
            frame,
            textvariable=split_page_size_var,
            values=["A0", "A1", "A2", "A3", "A4", "LETTER"],
            state="readonly",
            width=12,
        ).grid(row=0, column=1, sticky=tk.W, pady=(0, 8))

        ttk.Label(frame, text="Overlap (mm):").grid(row=1, column=0, sticky=tk.W, pady=(0, 8))
        ttk.Entry(frame, textvariable=split_overlap_var, width=14).grid(row=1, column=1, sticky=tk.W, pady=(0, 8))

        button_frame = ttk.Frame(frame)
        button_frame.grid(row=2, column=0, columnspan=2, sticky=tk.E, pady=(10, 0))

        def run_split_from_popup():
            try:
                overlap_mm = float(split_overlap_var.get())
                if overlap_mm < 0:
                    raise ValueError()
            except ValueError:
                messagebox.showerror(
                    "Invalid Overlap",
                    "Please enter a valid non-negative number for overlap (mm)",
                    parent=split_popup,
                )
                return

            self.overlap_var.set(str(overlap_mm))
            page_size_override = f"{split_page_size_var.get().upper()}_MULTI"
            split_popup.destroy()
            self._start_conversion(page_size_override=page_size_override, overlap_mm_override=overlap_mm)

        ttk.Button(button_frame, text="Cancel", command=split_popup.destroy).pack(side=tk.RIGHT)
        ttk.Button(button_frame, text="Start Split", command=run_split_from_popup).pack(side=tk.RIGHT, padx=(0, 8))

    def _start_conversion(self, page_size_override=None, overlap_mm_override=None):
        """Start conversion with optional page size override."""
        if not self.selected_files:
            messagebox.showwarning("No Files", "Please add supported input files to convert")
            return
        
        # Validate scale
        try:
            scale = float(self.scale_var.get())
            if scale <= 0:
                raise ValueError()
        except ValueError:
            messagebox.showerror("Invalid Scale", "Please enter a valid positive number for scale")
            return

        if overlap_mm_override is None:
            try:
                overlap_mm = float(self.overlap_var.get())
                if overlap_mm < 0:
                    raise ValueError()
            except ValueError:
                messagebox.showerror("Invalid Overlap", "Please enter a valid non-negative number for overlap (mm)")
                return
        else:
            overlap_mm = max(0.0, float(overlap_mm_override))

        dwg_cmd = self.dwg_cmd_var.get().strip()
        if dwg_cmd:
            os.environ['PDF_MODIFIER_DWG_TO_DXF_CMD'] = dwg_cmd
            self.log("DWG converter command applied from GUI settings")
        else:
            os.environ.pop('PDF_MODIFIER_DWG_TO_DXF_CMD', None)

        # Disable convert button
        self.convert_button.config(state='disabled')
        self.split_button.config(state='disabled')
        
        # Clear log
        self.log_text.config(state='normal')
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state='disabled')
        
        # Reset progress
        self.progress_var.set(0)

        if page_size_override:
            self.log(f"PDF Split mode enabled: using page size {page_size_override}")
            self.log(f"PDF Split overlap: {overlap_mm:.2f} mm")
        
        # Start conversion thread
        thread = threading.Thread(
            target=self.convert_files,
            args=(page_size_override, overlap_mm),
            daemon=True,
        )
        thread.start()
    
    def convert_files(self, page_size_override=None, overlap_mm=0.0):
        """Convert all files (runs in background thread)"""
        scale = float(self.scale_var.get())
        page_size = page_size_override or self.page_size_var.get()
        output_folder = self.output_folder_var.get()
        output_suffix = self.output_suffix_var.get().strip()

        output_folder = normalize_output_folder(output_folder)

        successful, failed = run_batch_conversion(
            selected_files=self.selected_files,
            scale=scale,
            overlap_mm=overlap_mm,
            page_size=page_size,
            output_suffix=output_suffix,
            output_folder=output_folder,
            log=self.log,
            update_status=self.update_status,
            set_progress=self.progress_var.set,
        )
        
        # Final summary
        self.log("-" * 80)
        self.log(f"\nConversion complete!")
        self.log(f"✅ Successful: {successful}")
        if failed > 0:
            self.log(f"❌ Failed: {failed}")
        
        self.update_status(f"Complete: {successful} successful, {failed} failed")
        
        # Re-enable convert button
        self.root.after(0, lambda: self.convert_button.config(state='normal'))
        self.root.after(0, lambda: self.split_button.config(state='normal'))
        
        # Show completion message
        if failed == 0:
            self.root.after(0, lambda: messagebox.showinfo(
                "Conversion Complete", 
                f"Successfully converted {successful} file(s)!"
            ))
        else:
            self.root.after(0, lambda: messagebox.showwarning(
                "Conversion Complete", 
                f"Converted {successful} file(s) successfully.\n{failed} file(s) failed."
            ))


def main():
    """Main entry point"""
    root = tk.Tk()
    app = PLTtoPDFGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
