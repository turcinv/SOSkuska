"""Build small text PDFs in test code, so no binary fixture is committed."""


def _escape(text):
    return text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')


def make_pdf(pages, *, use_form=False):
    """Return PDF bytes with one page per string; lines are split on '\\n'.

    Text uses Helvetica with WinAnsiEncoding, so keep to Latin-1 characters.
    An empty string gives a page with no text (like a scanned page).
    When requested, each nonempty page draws its text through one form XObject.
    """
    objects = []  # Object bodies; object n is objects[n-1].

    def add(body):
        objects.append(body)
        return len(objects)

    catalog = add(None); page_tree = add(None)
    font = add(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>')
    kids = []
    for text in pages:
        lines = [line for line in text.split('\n')] if text else []
        stream = b''
        if lines:
            parts = ['BT /F1 12 Tf 72 720 Td 14 TL']
            for line in lines:
                parts.append('(' + _escape(line) + ') Tj T*')
            parts.append('ET')
            stream = '\n'.join(parts).encode('latin-1')
        resources = b'<< /Font << /F1 %d 0 R >> >>' % font
        if use_form and stream:
            form = add(b'<< /Type /XObject /Subtype /Form /BBox [0 0 612 792] /Resources %s /Length %d >>\nstream\n'
                       % (resources, len(stream)) + stream + b'\nendstream')
            resources = b'<< /XObject << /Note %d 0 R >> >>' % form
            stream = b'/Note Do'
        content = add(b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'\nendstream')
        kids.append(add(b'<< /Type /Page /Parent %d 0 R /MediaBox [0 0 612 792] '
                        b'/Resources %s /Contents %d 0 R >>' % (page_tree, resources, content)))
    objects[catalog - 1] = b'<< /Type /Catalog /Pages %d 0 R >>' % page_tree
    objects[page_tree - 1] = (b'<< /Type /Pages /Kids [' + b' '.join(b'%d 0 R' % kid for kid in kids)
                              + b'] /Count %d >>' % len(kids))
    out = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b'%d 0 obj\n' % number + body + b'\nendobj\n'
    xref = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objects) + 1)
    for offset in offsets:
        out += b'%010d 00000 n \n' % offset
    out += b'trailer\n<< /Size %d /Root %d 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objects) + 1, catalog, xref)
    return bytes(out)


def encrypt_pdf(data, user_password, owner_password='owner'):
    """Encrypt with RC4-128, which pypdf handles without optional crypto packages."""
    import io
    from pypdf import PdfReader, PdfWriter
    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(data)))
    writer.encrypt(user_password, owner_password, algorithm='RC4-128')
    buffer = io.BytesIO(); writer.write(buffer)
    return buffer.getvalue()
