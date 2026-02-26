"""GUI layout builder for PLT to PDF application."""

import tkinter as tk
from tkinter import ttk, scrolledtext


def build_gui(app):
    """Create and attach GUI widgets to the app instance."""
    root = app.root

    main_frame = ttk.Frame(root, padding="10")
    main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)
    main_frame.columnconfigure(0, weight=1)
    main_frame.rowconfigure(2, weight=1)

    title_label = ttk.Label(
        main_frame,
        text="PLT to PDF Converter",
        font=('Arial', 16, 'bold')
    )
    title_label.grid(row=0, column=0, columnspan=3, pady=(0, 10))

    file_frame = ttk.LabelFrame(main_frame, text="Files", padding="10")
    file_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
    file_frame.columnconfigure(0, weight=1)
    file_frame.rowconfigure(1, weight=1)

    list_frame = ttk.Frame(file_frame)
    list_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
    list_frame.columnconfigure(0, weight=1)
    list_frame.rowconfigure(0, weight=1)

    app.file_listbox = tk.Listbox(list_frame, height=8)
    app.file_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

    scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=app.file_listbox.yview)
    scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
    app.file_listbox.config(yscrollcommand=scrollbar.set)

    btn_frame = ttk.Frame(file_frame)
    btn_frame.grid(row=2, column=0, columnspan=3, pady=(5, 0))

    ttk.Button(btn_frame, text="Add Files", command=app.add_files).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Add Folder", command=app.add_folder).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Clear List", command=app.clear_files).pack(side=tk.LEFT, padx=5)
    ttk.Button(btn_frame, text="Remove Selected", command=app.remove_selected).pack(side=tk.LEFT, padx=5)

    options_frame = ttk.LabelFrame(main_frame, text="Conversion Options", padding="10")
    options_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))

    ttk.Label(options_frame, text="Scale:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
    app.scale_var = tk.StringVar(value="1.0")
    scale_entry = ttk.Entry(options_frame, textvariable=app.scale_var, width=10)
    scale_entry.grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
    ttk.Label(options_frame, text="(1.0 = real size)").grid(row=0, column=2, sticky=tk.W)

    ttk.Label(options_frame, text="Page Size:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
    app.page_size_var = tk.StringVar(value="auto")
    page_size_combo = ttk.Combobox(
        options_frame,
        textvariable=app.page_size_var,
        values=[
            "auto", "A0", "A1", "A2", "A3", "A4", "LETTER",
            "A0_MULTI", "A1_MULTI", "A2_MULTI", "A3_MULTI", "A4_MULTI", "LETTER_MULTI"
        ],
        state="readonly",
        width=10
    )
    page_size_combo.grid(row=1, column=1, sticky=tk.W, padx=(0, 20), pady=(5, 0))
    ttk.Label(options_frame, text="(auto = fit to drawing)").grid(row=1, column=2, sticky=tk.W, pady=(5, 0))

    ttk.Label(options_frame, text="Overlap (mm):").grid(row=2, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
    app.overlap_var = tk.StringVar(value="0.0")
    overlap_entry = ttk.Entry(options_frame, textvariable=app.overlap_var, width=10)
    overlap_entry.grid(row=2, column=1, sticky=tk.W, padx=(0, 20), pady=(5, 0))
    ttk.Label(options_frame, text="(used in split modes)").grid(row=2, column=2, sticky=tk.W, pady=(5, 0))

    ttk.Label(options_frame, text="Output Folder:").grid(row=3, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
    app.output_folder_var = tk.StringVar(value="Same as input files")
    output_entry = ttk.Entry(options_frame, textvariable=app.output_folder_var, width=40)
    output_entry.grid(row=3, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=(5, 0))
    ttk.Button(options_frame, text="Browse", command=app.browse_output_folder).grid(row=3, column=3, padx=(5, 0), pady=(5, 0))

    ttk.Label(options_frame, text="Output Suffix:").grid(row=4, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
    app.output_suffix_var = tk.StringVar(value="")
    suffix_entry = ttk.Entry(options_frame, textvariable=app.output_suffix_var, width=10)
    suffix_entry.grid(row=4, column=1, sticky=tk.W, padx=(0, 20), pady=(5, 0))
    ttk.Label(options_frame, text="(example: _split, _a4)").grid(row=4, column=2, sticky=tk.W, pady=(5, 0))

    ttk.Label(options_frame, text="DWG→DXF Cmd:").grid(row=5, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
    app.dwg_cmd_var = tk.StringVar(value="")
    dwg_cmd_entry = ttk.Entry(options_frame, textvariable=app.dwg_cmd_var, width=40)
    dwg_cmd_entry.grid(row=5, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=(5, 0))
    ttk.Label(options_frame, text="(use {input} and {output})").grid(row=5, column=3, sticky=tk.W, pady=(5, 0))

    options_frame.columnconfigure(2, weight=1)

    log_frame = ttk.LabelFrame(main_frame, text="Conversion Log", padding="10")
    log_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
    log_frame.columnconfigure(0, weight=1)
    log_frame.rowconfigure(0, weight=1)

    app.log_text = scrolledtext.ScrolledText(log_frame, height=10, state='disabled')
    app.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

    app.progress_var = tk.DoubleVar()
    app.progress_bar = ttk.Progressbar(
        main_frame,
        variable=app.progress_var,
        maximum=100
    )
    app.progress_bar.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))

    action_frame = ttk.Frame(main_frame)
    action_frame.grid(row=5, column=0, columnspan=3, pady=(0, 5))

    app.convert_button = ttk.Button(
        action_frame,
        text="Convert All",
        command=app.start_conversion,
        style='Accent.TButton'
    )
    app.convert_button.pack(side=tk.LEFT, padx=(0, 8))

    app.split_button = ttk.Button(
        action_frame,
        text="PDF Split",
        command=app.start_pdf_split_conversion
    )
    app.split_button.pack(side=tk.LEFT)

    app.status_var = tk.StringVar(value="Ready")
    status_label = ttk.Label(main_frame, textvariable=app.status_var)
    status_label.grid(row=6, column=0, columnspan=3)
