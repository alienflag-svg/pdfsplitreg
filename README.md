PDF Split By Regexp (pdfsplitreg)

A Windows GUI tool that splits multi-page PDF file to single-page files filtered with a regexp pattern. 
Each page is checked using the pattern, and if match is found, it's saved to a new file with a name generated 
according to a template. Pages that don't match the pattern are skipped. Works with the PDF text layer only. 

Features
- Regex search, first match per page
- Name template placeholder: {0},{1}... for groups, {name} for original file name, {date} for current date, {number} for index number

Requirements
- Python 3.14+ with: pdf_oxide

Install
```
pip install pdf_oxide 
```

Run
```
  python pdfsplitreg.py
```

LICENSE: MIT
