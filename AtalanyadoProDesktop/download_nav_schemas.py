from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from lxml import etree
import re


BASE_DIR = Path(__file__).resolve().parent
SCHEMA_DIR = BASE_DIR / "nav_schemas"

GITHUB_RAW = (
    "https://raw.githubusercontent.com/"
    "nav-gov-hu/Online-Invoice/master/"
    "src/schemas/nav/gov/hu/OSA/"
)

FILES = [
    "invoiceApi.xsd",
    "invoiceData.xsd"
]

XSD_NS = "http://www.w3.org/2001/XMLSchema"


def download_file(filename):

    url = GITHUB_RAW + filename

    request = Request(
        url,
        headers={
            "User-Agent": "AtalanyadoProDesktop/0.1"
        }
    )

    with urlopen(request, timeout=30) as response:
        content = response.read()

    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False
    )

    root = etree.fromstring(content, parser)

    expected = f"{{{XSD_NS}}}schema"

    if root.tag != expected:
        raise ValueError(
            f"Nem XSD-fájl érkezett: {filename}"
        )

    target = SCHEMA_DIR / filename

    target.write_bytes(content)

    print(f"LETÖLTVE: {filename}")

    return target


def inspect_dependencies(path):

    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False
    )

    document = etree.parse(str(path), parser)

    dependencies = []

    nodes = document.xpath(
        "//xs:import | //xs:include | //xs:redefine",
        namespaces={"xs": XSD_NS}
    )

    for node in nodes:

        namespace = node.get("namespace", "")
        location = node.get("schemaLocation", "")

        dependencies.append({
            "namespace": namespace,
            "location": location
        })

    return dependencies


def main():

    SCHEMA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("NAV XSD letöltés indítása...\n")

    failed = False

    for filename in FILES:

        try:
            download_file(filename)

        except (HTTPError, URLError, ValueError) as ex:

            failed = True

            print(
                f"HIBA: {filename}: {ex}"
            )

    print("\nXSD-függőségek:\n")

    for filename in FILES:

        path = SCHEMA_DIR / filename

        if not path.exists():
            continue

        try:
            dependencies = inspect_dependencies(path)

        except etree.XMLSyntaxError as ex:
            failed = True
            print(f"HIBÁS XSD: {filename}: {ex}")
            continue

        print(f"{filename}:")

        if not dependencies:
            print("  Nincs külső függőség.")

        for dependency in dependencies:

            namespace = dependency["namespace"]
            location = dependency["location"]

            print(
                f"  Namespace: {namespace or '-'}"
            )

            print(
                f"  Hivatkozás: {location or 'nincs megadva'}"
            )

            if location:

                local_path = (
                    path.parent / location
                ).resolve()

                if not local_path.is_file():

                    failed = True

                    print(
                        "  HIÁNYZÓ HELYI FÜGGŐSÉG"
                    )

            else:
                failed = True

                print(
                    "  IMPORTFELOLDÁS SZÜKSÉGES"
                )

    print("\nLetöltés ellenőrzése befejezve.")

    if failed:

        print(
            "\nA sémakészlet még nem teljes. "
            "A NAV XML-validálás egyelőre "
            "nem tekinthető működőnek."
        )

        raise SystemExit(1)

    print("\nA felsorolt függőségek elérhetők.")


if __name__ == "__main__":
    main()
