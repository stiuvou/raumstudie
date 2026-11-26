"""Bereitet eine einzelne Seite eines Chat-Anhangs für die visuelle Planlesung auf."""
import argparse
from pathlib import Path

from PIL import Image, ImageOps


def page_image(source, page):
    if source.suffix.lower() != '.pdf':
        if page != 1:
            raise ValueError('Bei einem Planfoto Seite 1 wählen.')
        with Image.open(source) as photo:
            photo.load()
            return ImageOps.exif_transpose(photo).convert('RGBA'), 1

    # Beide verbreiteten PDF-Laufzeiten liefern Seiten inklusive PDF-Drehung.
    # 3 Pixel je PDF-Punkt entsprechen 216 dpi. Grosse Planbögen begrenzen.
    try:
        import pypdfium2 as pdfium
    except ImportError:
        try:
            import fitz
        except ImportError:
            raise ValueError('Für PDF-Seiten pypdfium2 oder PyMuPDF verwenden. Alternativ die Planseite als Bild anhängen.') from None
        with fitz.open(source) as doc:
            if doc.needs_pass:
                raise ValueError('Für die Planlesung eine entsperrte PDF oder ein Seitenbild verwenden.')
            check_page(page, len(doc))
            sheet = doc[page-1]
            zoom = min(3, 4800 / max(sheet.rect.width, sheet.rect.height))
            pixels = sheet.get_pixmap(matrix=fitz.Matrix(zoom, zoom), colorspace=fitz.csRGB, alpha=False)
            return Image.frombytes('RGB', (pixels.width, pixels.height), pixels.samples), len(doc)
    with pdfium.PdfDocument(source) as doc:
        check_page(page, len(doc))
        sheet = doc[page-1]
        try:
            zoom = min(3, 4800 / max(sheet.get_size()))
            bitmap = sheet.render(scale=zoom)
            try:
                return bitmap.to_pil().copy(), len(doc)
            finally:
                bitmap.close()
        finally:
            sheet.close()


def check_page(page, count):
    if not 1 <= page <= count:
        raise ValueError(f'Seite {page} liegt ausserhalb der PDF mit {count} Seiten.')


def prepare(source, output, page):
    image, count = page_image(source, page)
    if image.mode == 'RGBA':
        paper = Image.new('RGB', image.size, 'white')
        paper.paste(image, mask=image.getchannel('A'))
    else:
        paper = image.convert('RGB')
    with output.open('xb') as dst:
        try:
            paper.save(dst, format='PNG')
        except BaseException:
            output.unlink(missing_ok=True)
            raise
    print(f'Seite {page}/{count} · {paper.width} × {paper.height} px · {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('quelle', type=Path)
    parser.add_argument('png', type=Path)
    parser.add_argument('--seite', type=int, default=1)
    args = parser.parse_args()
    prepare(args.quelle, args.png, args.seite)
