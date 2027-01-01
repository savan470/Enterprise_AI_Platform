"""Short-lived Linux parser for untrusted text-layer uploads. No filenames or logs."""
from io import BytesIO
import resource
import sys


def extract(blob):
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(blob), strict=True)
    if reader.is_encrypted or len(reader.pages) > 80:
        raise ValueError
    catalog = reader.root_object
    if any(k in catalog for k in ("/OpenAction", "/AA", "/AcroForm")):
        raise ValueError
    names = catalog.get("/Names")
    if names and any(k in names.get_object() for k in ("/JavaScript", "/EmbeddedFiles")):
        raise ValueError
    text = ""
    for page in reader.pages:
        if "/AA" in page:
            raise ValueError
        for ref in page.get("/Annots", []):
            annotation = ref.get_object()
            if "/AA" in annotation or annotation.get("/Subtype") == "/FileAttachment":
                raise ValueError
            if "/A" in annotation and annotation["/A"].get("/S") not in ("/URI", "/GoTo"):
                raise ValueError
        text += page.extract_text() + "\n"
        if len(text.strip()) > 12000:
            raise ValueError
    return text.strip()


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
    resource.setrlimit(resource.RLIMIT_CPU, (4, 4))
    try:
        sys.stdout.buffer.write(extract(sys.stdin.buffer.read()).encode("utf-8"))
    except Exception:
        raise SystemExit(1) from None
