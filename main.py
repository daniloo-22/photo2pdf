import customtkinter as ctk
from tkinter import filedialog
import tkinter as tk
from PIL import Image
import io
import os
import threading
import img2pdf

try:
    from pypdf import PdfWriter, PdfReader
except ImportError:
    from PyPDF2 import PdfWriter, PdfReader

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

SUPPORTED_IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif"}
SUPPORTED_ALL = SUPPORTED_IMAGES | {".pdf"}


class FileRow(ctk.CTkFrame):
    def __init__(self, master, index, path, on_up, on_down, on_remove, on_select,
                 is_first, is_last, **kwargs):
        super().__init__(master, **kwargs)

        ext = os.path.splitext(path)[1].lower()
        name = os.path.basename(path)

        # Thumbnail or icon
        if ext in SUPPORTED_IMAGES:
            try:
                img = Image.open(path)
                img.thumbnail((40, 40))
                thumb = ctk.CTkImage(img, size=(40, 40))
                lbl = ctk.CTkLabel(self, image=thumb, text="")
                lbl.image = thumb
                lbl.pack(side="left", padx=5, pady=3)
            except Exception:
                ctk.CTkLabel(self, text="🖼", width=40, font=ctk.CTkFont(size=18)).pack(side="left", padx=5)
        else:
            ctk.CTkLabel(self, text="📄", width=40, font=ctk.CTkFont(size=18)).pack(side="left", padx=5)

        # Name + type
        info = ctk.CTkFrame(self, fg_color="transparent")
        info.pack(side="left", fill="both", expand=True)
        ctk.CTkLabel(info, text=name, anchor="w", font=ctk.CTkFont(size=12),
                     wraplength=190).pack(fill="x")
        ctk.CTkLabel(info, text=ext.upper().lstrip("."), anchor="w",
                     font=ctk.CTkFont(size=10), text_color="gray50").pack(fill="x")

        self.bind("<Button-1>", lambda e: on_select(index))
        info.bind("<Button-1>", lambda e: on_select(index))

        # Reorder / delete buttons
        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.pack(side="right", padx=5)

        ctk.CTkButton(btns, text="↑", width=28, height=24,
                      command=lambda: on_up(index),
                      state="disabled" if is_first else "normal").pack(side="left", padx=1)
        ctk.CTkButton(btns, text="↓", width=28, height=24,
                      command=lambda: on_down(index),
                      state="disabled" if is_last else "normal").pack(side="left", padx=1)
        ctk.CTkButton(btns, text="🗑", width=28, height=24,
                      fg_color="#8b0000", hover_color="#600000",
                      command=lambda: on_remove(index)).pack(side="left", padx=1)


class Photo2Pdf(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Photo2Pdf")
        self.geometry("980x730")
        self.minsize(800, 600)
        self.files: list[str] = []
        icon_path = self._resource_path("logo1.ico")
        if os.path.isfile(icon_path):
            self.iconbitmap(icon_path)
        self._build_ui()

    @staticmethod
    def _resource_path(filename: str) -> str:
        import sys
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base, filename)

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        # Header
        hdr = ctk.CTkFrame(self, corner_radius=0, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text="Photo2Pdf",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(side="left", padx=20)

        # Main content row
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=10, pady=8)

        # ── Left panel ────────────────────────────────────────────────────────
        left = ctk.CTkFrame(content)
        left.pack(side="left", fill="both", expand=True, padx=(0, 6))

        ctk.CTkButton(left, text="➕ Aggiungi file", height=42,
                      font=ctk.CTkFont(size=14, weight="bold"),
                      command=self._add_files).pack(fill="x", padx=10, pady=(10, 6))

        ctk.CTkLabel(left, text="File importati:",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     anchor="w").pack(fill="x", padx=12)

        self.list_scroll = ctk.CTkScrollableFrame(left)
        self.list_scroll.pack(fill="both", expand=True, padx=10, pady=4)

        ctk.CTkLabel(left, text="Anteprima:",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     anchor="w").pack(fill="x", padx=12)

        self.preview_frame = ctk.CTkFrame(left, height=165)
        self.preview_frame.pack(fill="x", padx=10, pady=(2, 10))
        self.preview_frame.pack_propagate(False)
        self._preview_placeholder()

        # ── Right panel – settings ─────────────────────────────────────────
        right = ctk.CTkFrame(content, width=275)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        ctk.CTkLabel(right, text="Impostazioni",
                     font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(12, 8))

        # Quality slider
        q_row = ctk.CTkFrame(right, fg_color="transparent")
        q_row.pack(fill="x", padx=14)
        ctk.CTkLabel(q_row, text="Qualità immagini:", anchor="w").pack(side="left")
        self.quality_disp = ctk.CTkLabel(q_row, text="85", width=30)
        self.quality_disp.pack(side="right")

        self.quality_var = tk.IntVar(value=85)
        ctk.CTkSlider(right, from_=10, to=100, variable=self.quality_var,
                      command=lambda v: self.quality_disp.configure(text=str(int(v)))
                      ).pack(fill="x", padx=14, pady=(2, 10))

        self._separator(right)

        # Compression radio
        ctk.CTkLabel(right, text="Compressione PDF:",
                     font=ctk.CTkFont(size=12), anchor="w").pack(fill="x", padx=14, pady=(4, 2))
        self.compression_var = tk.StringVar(value="media")
        for val, lbl in [("alta", "Alta"), ("media", "Media"), ("bassa", "Bassa")]:
            ctk.CTkRadioButton(right, text=lbl, variable=self.compression_var,
                               value=val).pack(anchor="w", padx=24, pady=1)

        self._separator(right)

        # Orientation radio
        ctk.CTkLabel(right, text="Orientamento pagina:",
                     font=ctk.CTkFont(size=12), anchor="w").pack(fill="x", padx=14, pady=(4, 2))
        self.orient_var = tk.StringVar(value="auto")
        for val, lbl in [("auto", "Auto (da contenuto)"),
                         ("portrait", "Portrait"),
                         ("landscape", "Landscape")]:
            ctk.CTkRadioButton(right, text=lbl, variable=self.orient_var,
                               value=val).pack(anchor="w", padx=24, pady=1)

        self._separator(right)

        # Output name
        ctk.CTkLabel(right, text="Nome file output:", anchor="w").pack(fill="x", padx=14)
        self.output_name_entry = ctk.CTkEntry(right, placeholder_text="output.pdf")
        self.output_name_entry.insert(0, "output.pdf")
        self.output_name_entry.pack(fill="x", padx=14, pady=(2, 10))

        # Output folder
        ctk.CTkLabel(right, text="Cartella output:", anchor="w").pack(fill="x", padx=14)
        frow = ctk.CTkFrame(right, fg_color="transparent")
        frow.pack(fill="x", padx=14, pady=(2, 0))
        self.folder_entry = ctk.CTkEntry(frow)
        self.folder_entry.pack(side="left", fill="x", expand=True)
        default_folder = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.isdir(default_folder):
            default_folder = os.path.expanduser("~")
        self.folder_entry.insert(0, default_folder)
        ctk.CTkButton(frow, text="📁", width=38,
                      command=self._pick_folder).pack(side="right", padx=(4, 0))

        # ── Bottom bar ─────────────────────────────────────────────────────
        bar = ctk.CTkFrame(self, corner_radius=0, height=112)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        self.status_lbl = ctk.CTkLabel(bar, text="", font=ctk.CTkFont(size=12))
        self.status_lbl.pack(pady=(6, 0))

        self.progress_bar = ctk.CTkProgressBar(bar)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", padx=20, pady=4)

        self.create_btn = ctk.CTkButton(
            bar, text="📄 Crea PDF", height=46,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#2e7d32", hover_color="#1b5e20",
            state="disabled", command=self._create_pdf
        )
        self.create_btn.pack(fill="x", padx=20, pady=(0, 8))

    @staticmethod
    def _separator(parent):
        ctk.CTkFrame(parent, height=1, fg_color="gray30").pack(fill="x", padx=14, pady=5)

    # ── Preview ────────────────────────────────────────────────────────────

    def _preview_placeholder(self):
        for w in self.preview_frame.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.preview_frame, text="Nessun file selezionato",
                     text_color="gray").pack(expand=True)

    def _show_preview(self, path: str):
        for w in self.preview_frame.winfo_children():
            w.destroy()
        ext = os.path.splitext(path)[1].lower()
        if ext in SUPPORTED_IMAGES:
            try:
                img = Image.open(path)
                img.thumbnail((260, 155))
                photo = ctk.CTkImage(img, size=img.size)
                lbl = ctk.CTkLabel(self.preview_frame, image=photo, text="")
                lbl.image = photo
                lbl.pack(expand=True)
                return
            except Exception:
                pass
        ctk.CTkLabel(self.preview_frame,
                     text=f"📄  {os.path.basename(path)}",
                     font=ctk.CTkFont(size=13)).pack(expand=True)

    # ── File list management ───────────────────────────────────────────────

    def _add_files(self):
        paths = filedialog.askopenfilenames(
            title="Seleziona file",
            filetypes=[
                ("File supportati", "*.png *.jpg *.jpeg *.webp *.bmp *.tiff *.tif *.pdf"),
                ("Immagini", "*.png *.jpg *.jpeg *.webp *.bmp *.tiff *.tif"),
                ("PDF", "*.pdf"),
                ("Tutti i file", "*.*"),
            ]
        )
        skipped = []
        for p in paths:
            if p in self.files:
                continue
            if os.path.splitext(p)[1].lower() not in SUPPORTED_ALL:
                skipped.append(os.path.basename(p))
                continue
            self.files.append(p)

        if skipped:
            self._set_status(f"File non supportati ignorati: {', '.join(skipped)}", error=True)
        self._refresh_list()

    def _refresh_list(self):
        for w in self.list_scroll.winfo_children():
            w.destroy()
        n = len(self.files)
        for i, path in enumerate(self.files):
            row = FileRow(
                self.list_scroll, i, path,
                on_up=self._move_up, on_down=self._move_down,
                on_remove=self._remove_file, on_select=self._select_file,
                is_first=(i == 0), is_last=(i == n - 1)
            )
            row.pack(fill="x", pady=2, padx=2)
        self.create_btn.configure(state="normal" if self.files else "disabled")

    def _select_file(self, idx: int):
        self._show_preview(self.files[idx])

    def _move_up(self, idx: int):
        if idx > 0:
            self.files[idx], self.files[idx - 1] = self.files[idx - 1], self.files[idx]
            self._refresh_list()

    def _move_down(self, idx: int):
        if idx < len(self.files) - 1:
            self.files[idx], self.files[idx + 1] = self.files[idx + 1], self.files[idx]
            self._refresh_list()

    def _remove_file(self, idx: int):
        self.files.pop(idx)
        self._refresh_list()
        if not self.files:
            self._preview_placeholder()

    def _pick_folder(self):
        d = filedialog.askdirectory()
        if d:
            self.folder_entry.delete(0, "end")
            self.folder_entry.insert(0, d)

    # ── PDF creation ───────────────────────────────────────────────────────

    def _create_pdf(self):
        name = self.output_name_entry.get().strip() or "output.pdf"
        if not name.lower().endswith(".pdf"):
            name += ".pdf"
        folder = self.folder_entry.get().strip() or os.path.expanduser("~")
        output_path = os.path.join(folder, name)

        quality = self.quality_var.get()
        orientation = self.orient_var.get()
        compression = self.compression_var.get()

        self.create_btn.configure(state="disabled")
        self._set_status("Creazione in corso…")
        self.progress_bar.set(0)

        threading.Thread(
            target=self._worker,
            args=(output_path, quality, orientation, compression),
            daemon=True
        ).start()

    def _worker(self, output_path: str, quality: int, orientation: str, compression: str):
        try:
            out_dir = os.path.dirname(os.path.abspath(output_path))
            os.makedirs(out_dir, exist_ok=True)

            writer = PdfWriter()
            total = len(self.files)

            for i, path in enumerate(self.files):
                ext = os.path.splitext(path)[1].lower()
                if ext == ".pdf":
                    reader = PdfReader(path)
                    for page in reader.pages:
                        writer.add_page(page)
                else:
                    pdf_bytes = self._img_to_pdf(path, quality, orientation)
                    for page in PdfReader(io.BytesIO(pdf_bytes)).pages:
                        writer.add_page(page)

                self.after(0, self.progress_bar.set, (i + 1) / total)

            if compression == "alta":
                writer.compress_identical_objects(
                    remove_identicals=True, remove_orphans=True
                )

            with open(output_path, "wb") as f:
                writer.write(f)

            self.after(0, self._done, output_path)
        except Exception as exc:
            self.after(0, self._error, str(exc))

    @staticmethod
    def _img_to_pdf(path: str, quality: int, orientation: str) -> bytes:
        img = Image.open(path)

        if orientation == "portrait" and img.width > img.height:
            img = img.rotate(90, expand=True)
        elif orientation == "landscape" and img.height > img.width:
            img = img.rotate(90, expand=True)

        # Flatten transparency to white background
        if img.mode in ("RGBA", "LA", "P"):
            if img.mode == "P":
                img = img.convert("RGBA")
            bg = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode in ("RGBA", "LA"):
                bg.paste(img, mask=img.split()[-1])
            else:
                bg.paste(img)
            img = bg
        elif img.mode != "RGB":
            img = img.convert("RGB")

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        return img2pdf.convert(buf.getvalue())

    # ── Status helpers ─────────────────────────────────────────────────────

    def _done(self, path: str):
        self._set_status(f"✓ PDF creato: {path}", color="#2ecc71")
        self.progress_bar.set(1)
        self.create_btn.configure(state="normal")

    def _error(self, msg: str):
        self._set_status(f"✗ Errore: {msg}", error=True)
        self.progress_bar.set(0)
        self.create_btn.configure(state="normal")

    def _set_status(self, msg: str, error: bool = False, color: str | None = None):
        c = color if color else ("#e74c3c" if error else "white")
        self.status_lbl.configure(text=msg, text_color=c)


if __name__ == "__main__":
    app = Photo2Pdf()
    app.mainloop()
