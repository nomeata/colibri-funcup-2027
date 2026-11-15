#!/usr/bin/env python3

# Checks the internal links of the generated site in _out: every relative
# href or src must point to an existing file, and every #fragment to an id
# in that file. This includes the icons (<use href="#i-...">) and the links
# in the popups of the maps, which are inside JavaScript strings.

import os
import re
import sys
from urllib.parse import unquote, urlsplit

OUT = "_out"

# attributes in HTML, or in HTML inside JavaScript strings (with \")
link_re = re.compile(r'\b(?:href|src)=\\?"([^"\\]*)')
id_re = re.compile(r'\bid=\\?"([^"\\]*)')

def main():
    pages = {}
    for root, _, files in os.walk(OUT):
        for name in files:
            if name.endswith(".html"):
                path = os.path.relpath(os.path.join(root, name), OUT)
                with open(os.path.join(root, name), encoding="utf-8") as f:
                    pages[path] = f.read()
    ids = {path: set(id_re.findall(text)) for path, text in pages.items()}

    errors = []
    checked = 0
    for path, text in sorted(pages.items()):
        for link in set(link_re.findall(text)):
            url = urlsplit(link)
            if url.scheme or url.netloc or link.startswith("//"):
                continue  # external
            target = os.path.normpath(os.path.join(os.path.dirname(path), unquote(url.path))) if url.path else path
            checked += 1
            if not os.path.exists(os.path.join(OUT, target)):
                errors.append(f"{path}: {link}: no such file")
            elif url.fragment and target in ids and unquote(url.fragment) not in ids[target]:
                errors.append(f"{path}: {link}: no such id in {target}")

    for e in errors:
        print(e)
    print(f"Checked {checked} links in {len(pages)} pages, {len(errors)} broken")
    sys.exit(1 if errors else 0)

if __name__ == "__main__":
    main()
