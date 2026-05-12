# 🖼️ Photo2Pdf

> Convert images and merge PDFs into a single clean file.

Photo2Pdf lets you import images and existing PDFs, reorder them freely, adjust quality and compression, choose page orientation — then export everything as one PDF in seconds.

---

## ✨ Features

- 📂 Import PNG, JPG, JPEG, WEBP, BMP, TIFF and existing PDF files
- 🔀 Reorder files freely with ↑ ↓ buttons, remove any item individually
- 🖼️ Thumbnail preview for images, page icon for PDFs
- 🎚️ Adjustable image quality (10–100)
- 🗜️ Compression level: high / medium / low
- 📐 Page orientation: Auto, Portrait or Landscape
- 📁 Choose output folder and filename
- 📄 Merges everything into a single PDF
- 🖥️ Clean dark UI built with customtkinter

---

## 🚀 Usage

1. Launch `Photo2Pdf.exe`
2. Click **➕ Aggiungi file** to import images and/or PDFs
3. Reorder the list as needed with ↑ ↓ arrows
4. Set quality, compression, orientation, output name and folder
5. Click **📄 Crea PDF** — done!

---

## 🛠️ Build from source

**Requirements:** Python 3.11+

```bash
pip install customtkinter pillow pypdf img2pdf pyinstaller
pyinstaller --onefile --windowed --name Photo2Pdf main.py
```

The executable will be at `dist/Photo2Pdf.exe`.

---

## 📦 Tech Stack

| Library | Purpose |
|---|---|
| customtkinter | Dark UI |
| Pillow | Image processing |
| pypdf | PDF merging |
| img2pdf | Image to PDF conversion |
| PyInstaller | Build to .exe |

---

## 📄 License

MIT
