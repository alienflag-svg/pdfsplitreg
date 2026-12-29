import os
import re
import sys
import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext





# try:
#     import pymupdf as fitz
# except ImportError:
#     raise SystemExit("Install dependency: pip install pymupdf")


try:
    from pdf_oxide import PdfDocument
except ImportError:
    raise SystemExit("Install dependency: pip install pdf_oxide")


def safe_filename(name):
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip().rstrip(".")


def unique_path(dst):
    if not os.path.exists(dst):
        return dst
    base, ext = os.path.splitext(dst)
    i = 1
    while os.path.exists(f"{base}_{i}{ext}"):
        i += 1
    return f"{base}_{i}{ext}"


def process_pdf(pdf_path, dest_folder, search_pattern, name_template, log, stop_event=None,
                dry_run=True):
    def stopped():
        return stop_event is not None and stop_event.is_set()

    log("Processing...\n")

    try:
        regex = re.compile(search_pattern)
    except re.error as e:
        log(f"Wrong search pattern: {e}\n")
        return

    try:
        doc = PdfDocument(pdf_path)
        #doc = fitz.open(pdf_path)
    except Exception as e:
        log(f"Couldn't open PDF: {e}\n")
        return

    base = os.path.splitext(os.path.basename(pdf_path))[0]
    today = datetime.date.today().strftime("%Y.%m.%d")

    try:
        #total = len(doc)
        total = doc.page_count() 

        log(f"Pages total: {total}\n"
            f"Destination folder: {dest_folder}\n"
            f"Search pattern: {search_pattern}\n"
            f"Name template:   {name_template}\n"
            f"Dry run:   {dry_run}\n"
            + "=" * 60 + "\n")

        saved = 0
        skipped_no_text = 0
        skipped_no_match = 0

        for i in range(total):
            if stopped():
                log("\n[HALT] Halt upon user request.\n")
                return

            #page = doc[i]
            text = doc.extract_text(i)
            #text = page.get_text("text")
            if not text.strip():
                skipped_no_text += 1
                log(f"[page {i+1}] skipped — no text layer\n")
                continue

            match = regex.search(text)
            if not match:
                skipped_no_match += 1
                log(f"[page {i+1}] skipped — pattern not found\n")
                continue

            groups = match.groups()
            number = saved + 1
            page_number = i + 1
            try:
                new_base = name_template.format(
                    *groups, name=base, date=today, number=number, page=page_number
                )
            except (IndexError, KeyError, ValueError) as e:
                log(f"[page {i+1}] wrong filename template: {e}\n")
                continue

            new_base = safe_filename(new_base)
            if not new_base:
                log(f"[page {i+1}] skipped - empty result string\n")
                continue

            dst = os.path.join(dest_folder, new_base + ".pdf")
            if os.path.exists(dst):
                dst = unique_path(dst)

            if(not dry_run):
                try:
                    # new_doc = fitz.open()
                    # new_doc.insert_pdf(doc, from_page=i, to_page=i)
                    # new_doc.save(dst)
                    # new_doc.close()
                    doc.extract_pages([i], dst)
                except Exception as e:
                    log(f"[page {i+1}] failed to save: {e}\n")
                    continue

                saved += 1
                log(f"[page {i+1}] OK -> {os.path.basename(dst)}  "
                    f"(match: '{match.group(0)}')\n")
            else:
                saved += 1
                log(f"TEST: [page {i+1}] OK -> {os.path.basename(dst)}  "
                    f"(match: '{match.group(0)}')\n")

        log("=" * 60 + "\n"
            f"Pages saved: {saved}\n"
            f"Skipped (no text): {skipped_no_text}\n"
            f"Skipped (no match): {skipped_no_match}\n"
            "Done.\n")
    finally:
        try:
            doc.close()
        except Exception:
            pass


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PDF Split by Regexp")
        self.geometry("760x520")
        self.resizable(True, True)

        #icon = tk.PhotoImage(file="icon.png")
        #self.iconphoto(True, icon)

        pad = {"padx": 6, "pady": 4}
        row = 0

        tk.Label(
                    self,
                    text="A multi-page PDF splitting tool, checks the text on each page against a regex pattern and saves"
                     " the page to a separate file if it passes the check."
                      " Works with files that contain a text layer.",
                     wraplength=720, justify="left",
                ).grid(row=row, column=0, columnspan=3, sticky="w", **pad)
        row += 1

        tk.Label(self, text="PDF-файл:").grid(row=row, column=0, sticky="w", **pad)
        self.pdf_var = tk.StringVar()
        tk.Entry(self, textvariable=self.pdf_var, width=70).grid(
            row=row, column=1, sticky="we", **pad)
        tk.Button(self, text="View...", command=self.choose_pdf).grid(row=row, column=2, **pad)
        row += 1

        tk.Label(self, text="Destination folder:").grid(row=row, column=0, sticky="w", **pad)
        self.dest_var = tk.StringVar()
        tk.Entry(self, textvariable=self.dest_var, width=70).grid(
            row=row, column=1, sticky="we", **pad)
        tk.Button(self, text="View…", command=self.choose_dest).grid(row=row, column=2, **pad)
        row += 1

        tk.Label(self, text="Search pattern (RegEx):").grid(row=row, column=0, sticky="w", **pad)
        self.search_var = tk.StringVar(value=r"(\d+)\.")
        tk.Entry(self, textvariable=self.search_var, width=70).grid(
            row=row, column=1, sticky="we", **pad)
        row += 1        

        tk.Label(self, text="Template for filenames:").grid(row=row, column=0, sticky="w", **pad)
        self.name_var = tk.StringVar(value="{name} - page {page} - #{0}")
        tk.Entry(self, textvariable=self.name_var, width=70).grid(
            row=row, column=1, sticky="we", **pad)
        row += 1

        tk.Label(
            self,
            text="Placeholders for the filename template: {0},{1}… — regex groups; {name} — original file name; "
                 "{date} — YYYY.MM.DD;  {number} — file number in order; {page} - original page number. ",
            fg="gray", wraplength=720, justify="left",
        ).grid(row=row, column=0, columnspan=3, sticky="w", **pad)
        row += 1
        
        # Пробный прогон
        self.dry_run_var = tk.BooleanVar(value=True)
        tk.Checkbutton(self, text="Test run (no rename or move, just log)",
                    variable=self.dry_run_var).grid(row=row, column=0, columnspan=3, sticky="w", **pad)
        
        row += 1


        btn_frame = tk.Frame(self)
        btn_frame.grid(row=row, column=0, columnspan=3, sticky="we", **pad)
        row += 1

        self.run_btn = tk.Button(btn_frame, text="Start", command=self.start, height=2)
        self.run_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.stop_btn = tk.Button(btn_frame, text="Stop", command=self.stop,
                                  height=2, state="disabled")
        self.stop_btn.pack(side="left", fill="x", expand=True, padx=(4, 0))

        import threading
        self.stop_event = threading.Event()

        self.log_widget = scrolledtext.ScrolledText(self, height=18, state="disabled")
        self.log_widget.grid(row=row, column=0, columnspan=3, sticky="nsew", **pad)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(row, weight=1)

    def choose_pdf(self):
        p = filedialog.askopenfilename(
            title="Select PDF",
            filetypes=[("PDF", "*.pdf"), ("All files", "*.*")])
        if p:
            self.pdf_var.set(p)
            # Автоматически подставляем каталог файла в папку назначения
            self.dest_var.set(os.path.dirname(os.path.abspath(p)))

    def choose_dest(self):
        p = filedialog.askdirectory()
        if p:
            self.dest_var.set(p)

    # --- лог ---
    def log(self, msg):
        from datetime import datetime
        self.log_widget.configure(state="normal")
        self.log_widget.insert("end", datetime.now().strftime("%H:%M:%S")+" "+ msg)
        self.log_widget.see("end")
        self.log_widget.configure(state="disabled")

    def stop(self):
        self.stop_event.set()
        self.stop_btn.configure(state="disabled")
        self.log("\n[CALL] Halting...\n")

    def _reset_buttons(self):
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.stop_event.clear()

    def start(self):
        pdf_path = self.pdf_var.get().strip()
        dest = self.dest_var.get().strip()
        search = self.search_var.get()
        name_tpl = self.name_var.get().strip()

        if not pdf_path or not os.path.isfile(pdf_path):
            messagebox.showerror("Error", "Select existing PDF file.")
            return
        if not pdf_path.lower().endswith(".pdf"):
            messagebox.showerror("Error", "Not a PDF file.")
            return
        if not dest or not os.path.isdir(dest):
            messagebox.showerror("Error", "Select existing folder.")
            return
        if not search:
            messagebox.showerror("Error", "Fill in search pattern.")
            return
        if not name_tpl:
            messagebox.showerror("Error", "Fill in name template.")
            return

        self.stop_event.clear()
        self.run_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.log_widget.configure(state="normal")
        self.log_widget.delete("1.0", "end")
        self.log_widget.configure(state="disabled")

        import threading

        def worker():
            try:
                process_pdf(pdf_path, dest, search, name_tpl, self.log,
                            stop_event=self.stop_event, dry_run=self.dry_run_var)
            finally:
                self.after(0, self._reset_buttons)

        threading.Thread(target=worker, daemon=True).start()


if __name__ == "__main__":
    App().mainloop()