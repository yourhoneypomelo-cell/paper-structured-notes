#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Check that the public repository shows the Skill as it is here, without a login.

Reads line 1 of submission/GITHUB_URL.txt. With no credential it then opens the repository page and
downloads the archive of the default branch, and compares every file of submission/ with the file of
the same path in the archive, byte by byte.

Prints one line that starts with "PUBLIC OK" and exits 0 when the page opens and every file is the
same. Otherwise it lists what differs and exits 1.

    python tools/check_github_url.py
"""
from __future__ import annotations

import io
import os
import re
import sys
import urllib.error
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUBMISSION = os.path.join(ROOT, "submission")
URL_FILE = os.path.join(SUBMISSION, "GITHUB_URL.txt")
LINK = re.compile(r"^https://github\.com/([A-Za-z0-9_.\-]+)/([A-Za-z0-9_.\-]+?)(?:\.git)?/?$")


def fetch(url):
    """(status, body) of a GET without any credential."""
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (public link check)"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler())  # no auth handler, no cookies
    try:
        with opener.open(request, timeout=90) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, b""
    except Exception as exc:  # network trouble is reported, not raised
        return None, str(exc).encode("utf-8", "replace")


def local_files():
    out = {}
    for folder, dirs, files in os.walk(SUBMISSION):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for name in files:
            full = os.path.join(folder, name)
            out[os.path.relpath(full, SUBMISSION).replace(os.sep, "/")] = open(full, "rb").read()
    return out


def main():
    if not os.path.isfile(URL_FILE):
        print("PUBLIC FAIL: submission/GITHUB_URL.txt does not exist")
        return 1
    lines = open(URL_FILE, "r", encoding="utf-8").read().split("\n")
    link = lines[0].strip()
    match = LINK.match(link)
    if not match:
        print("PUBLIC FAIL: line 1 of GITHUB_URL.txt is not a link of the form https://github.com/<owner>/<repository>: %r" % link)
        return 1
    owner, repo = match.group(1), match.group(2)
    status, body = fetch(link)
    if status != 200:
        print("PUBLIC FAIL: %s answers %s without a login" % (link, status if status else body.decode("utf-8", "replace")))
        return 1
    page = body.decode("utf-8", "replace")
    if "SKILL.md" not in page and "submission" not in page:
        print("PUBLIC FAIL: the page of %s does not show the Skill folder" % link)
        return 1
    status, body = fetch("https://codeload.github.com/%s/%s/zip/HEAD" % (owner, repo))
    if status != 200:
        print("PUBLIC FAIL: the archive of %s answers %s without a login" % (link, status))
        return 1
    remote = {}
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        for name in archive.namelist():
            parts = name.split("/", 1)
            if len(parts) == 2 and parts[1].startswith("submission/") and not name.endswith("/"):
                remote[parts[1][len("submission/"):]] = archive.read(name)
    local = local_files()
    differ = sorted(rel for rel in local if rel in remote and remote[rel] != local[rel])
    missing = sorted(rel for rel in local if rel not in remote)
    extra = sorted(rel for rel in remote if rel not in local)
    if differ or missing or extra:
        print("PUBLIC FAIL: %s does not show the Skill as it is here" % link)
        for title, names in (("differs", differ), ("not in the repository", missing), ("only in the repository", extra)):
            for rel in names:
                print("  %s: submission/%s" % (title, rel))
        return 1
    print("PUBLIC OK: %s opens without a login (HTTP 200) and its submission/ folder holds the same %d files, "
          "byte for byte, as the Skill here" % (link, len(local)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
