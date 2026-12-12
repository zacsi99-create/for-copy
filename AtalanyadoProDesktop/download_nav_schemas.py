import truststore
truststore.inject_into_ssl()
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

import ssl
import certifi

def download(url):

    request = Request(
        url,
        headers={
            "User-Agent": "AtalanyadoProDesktop",
            "Accept": "application/json"
        }
    )

    context = ssl.create_default_context(
        cafile=certifi.where()
    )

    with urlopen(
        request,
        timeout=60,
        context=context
    ) as response:
        return response.read()

from lxml import etree


BASE_DIR = Path(__file__).resolve().parent
SCHEMA_DIR = BASE_DIR / "nav_schemas"

REPOSITORY = "nav-gov-hu/Online-Invoice"
BRANCH = "master"

API_URL = (
    f"https://api.github.com/repos/"
    f"{REPOSITORY}/git/trees/{BRANCH}?recursive=1"
)

RAW_URL = (
    f"https://raw.githubusercontent.com/"
    f"{REPOSITORY}/{BRANCH}/"
)

REQUIRED = [
    "invoiceApi.xsd",
    "invoiceData.xsd",
    "invoiceBase.xsd",
    "common.xsd"
]

XSD_NS = "http://www.w3.org/2001/XMLSchema"


def download(url):

    request = Request(
        url,
        headers={
            "User-Agent": "AtalanyadoProDesktop",
            "Accept": "application/json"
        }
    )

    with urlopen(request, timeout=60) as response:
        return response.read()


def get_repository_files():

    data = json.loads(
        download(API_URL).decode("utf-8")
    )

    if data.get("truncated"):
        raise RuntimeError(
            "A GitHub fájllista nem teljes."
        )

    return [
        item["path"]
        for item in data["tree"]
        if item["type"] == "blob"
        and item["path"].lower().endswith(".xsd")
    ]


def find_schema(files, filename):

    matches = [
        path
        for path in files
        if Path(path).name.lower() == filename.lower()
    ]

    if not matches:
        raise FileNotFoundError(
            f"Nem található: {filename}"
        )

    preferred = [
        path
        for path in matches
        if "/schemas/" in path
    ]

    if preferred:
        matches = preferred

    return sorted(matches)[0]


def validate_xsd_file(content, filename):

    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False
    )

    root = etree.fromstring(content, parser)

    if root.tag != f"{{{XSD_NS}}}schema":
        raise ValueError(
            f"Nem érvényes XSD: {filename}"
        )

    return root.get("targetNamespace", "")


def main():

    SCHEMA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("NAV XSD fájlok keresése...")

    files = get_repository_files()

    manifest = {}

    for filename in REQUIRED:

        repository_path = find_schema(
            files,
            filename
        )

        content = download(
            RAW_URL + repository_path
        )

        namespace = validate_xsd_file(
            content,
            filename
        )

        destination = SCHEMA_DIR / filename

        destination.write_bytes(content)

        manifest[filename] = {
            "repository_path": repository_path,
            "namespace": namespace
        }

        print(f"OK: {filename}")
        print(f"    {repository_path}")

    manifest_file = (
        SCHEMA_DIR / "manifest.json"
    )

    manifest_file.write_text(
        json.dumps(
            manifest,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("\nNAV XSD letöltés kész.")


if __name__ == "__main__":

    try:
        main()

    except (
        HTTPError,
        URLError,
        RuntimeError,
        ValueError,
        FileNotFoundError
    ) as ex:

        print(f"HIBA: {ex}")
        raise SystemExit(1)
