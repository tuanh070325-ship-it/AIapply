"""Render source-backed public CV drafts. Does not call a model or submit anything."""
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pypdf import PdfReader
from tailor.pdf_converter import md_to_pdf


def main():
    variants = {
        'cv_dev.md': 'LeVanPhap_Dev_Intern.pdf',
        'cv_ai.md': 'LeVanPhap_AI_Integration_Intern.pdf',
        'cv_zinza_javascript.md': 'LeVanPhap_Zinza_JavaScript_Intern.pdf',
        'cv_weaverse.md': 'LeVanPhap_Weaverse_Software_Engineer_Intern.pdf',
    }
    destination = ROOT / 'output/pdf'
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as directory:
        for source, name in variants.items():
            temp = Path(directory) / source
            shutil.copy2(ROOT/'candidate'/source, temp)
            pdf = md_to_pdf(temp)
            reader = PdfReader(str(pdf))
            text = '\n'.join(page.extract_text() for page in reader.pages)
            if len(reader.pages) != 1 or '0328673102' not in text or 'phap.lv1106@gmail.com' not in text:
                raise ValueError('CV failed one-page/contact checks: ' + source)
            if '11/06/2006' in text:
                raise ValueError('Birth date should stay out of public CV')
            shutil.copy2(pdf, destination/name)
            print(destination/name)


if __name__ == '__main__':
    main()
