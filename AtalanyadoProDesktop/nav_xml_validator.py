from pathlib import Path

from lxml import etree


class NAVXMLValidationError(Exception):
    pass


class NAVSchemaResolver(etree.Resolver):

    NAMESPACE_FILES = {
        "http://schemas.nav.gov.hu/NTCA/1.0/common":
            "common.xsd",

        "http://schemas.nav.gov.hu/OSA/3.0/base":
            "invoiceBase.xsd",

        "http://schemas.nav.gov.hu/OSA/3.0/data":
            "invoiceData.xsd",

        "http://schemas.nav.gov.hu/OSA/3.0/api":
            "invoiceApi.xsd"
    }

    def __init__(self, schema_dir):
        super().__init__()
        self.schema_dir = Path(schema_dir)

    def resolve(self, url, pubid, context):

        filename = Path(url).name

        if url in self.NAMESPACE_FILES:
            filename = self.NAMESPACE_FILES[url]

        allowed = set(
            self.NAMESPACE_FILES.values()
        )

        if filename not in allowed:
            raise NAVXMLValidationError(
                f"Ismeretlen XSD-hivatkozás: {url}"
            )

        path = self.schema_dir / filename

        if not path.is_file():
            raise NAVXMLValidationError(
                f"Hiányzó XSD: {filename}"
            )

        return self.resolve_filename(
            str(path),
            context
        )


class NAVXMLValidator:

    XSD_NS = "http://www.w3.org/2001/XMLSchema"

    SCHEMAS = {
        "api": "invoiceApi.xsd",
        "data": "invoiceData.xsd",
        "base": "invoiceBase.xsd"
    }

    NAMESPACE_FILES = (
        NAVSchemaResolver.NAMESPACE_FILES
    )

    def __init__(self, schema_dir=None):

        if schema_dir is None:
            schema_dir = (
                Path(__file__).resolve().parent
                / "nav_schemas"
            )

        self.schema_dir = Path(schema_dir).resolve()
        self.cache = {}

    def _create_parser(self):

        parser = etree.XMLParser(
            resolve_entities=False,
            no_network=True,
            load_dtd=False,
            huge_tree=False
        )

        parser.resolvers.add(
            NAVSchemaResolver(self.schema_dir)
        )

        return parser

    def _load_schema(self, schema_type):

        if schema_type in self.cache:
            return self.cache[schema_type]

        if schema_type not in self.SCHEMAS:
            raise NAVXMLValidationError(
                f"Ismeretlen séma: {schema_type}"
            )

        filename = self.SCHEMAS[schema_type]
        path = self.schema_dir / filename

        if not path.is_file():
            raise NAVXMLValidationError(
                f"Hiányzó NAV XSD: {path}"
            )

        parser = self._create_parser()

        try:
            document = etree.parse(
                str(path),
                parser
            )

            imports = document.xpath(
                "//xs:import",
                namespaces={
                    "xs": self.XSD_NS
                }
            )

            for item in imports:

                namespace = item.get("namespace")

                if namespace not in self.NAMESPACE_FILES:
                    continue

                filename = self.NAMESPACE_FILES[
                    namespace
                ]

                if not item.get("schemaLocation"):
                    item.set(
                        "schemaLocation",
                        filename
                    )

            schema = etree.XMLSchema(document)

        except (
            etree.XMLSyntaxError,
            etree.XMLSchemaParseError,
            OSError
        ) as ex:

            raise NAVXMLValidationError(
                f"XSD betöltési hiba: {ex}"
            ) from ex

        self.cache[schema_type] = schema

        return schema

    def validate(self, xml_content, schema_type="api"):

        schema = self._load_schema(schema_type)

        parser = self._create_parser()

        try:
            if isinstance(xml_content, str):
                xml_content = xml_content.encode("utf-8")

            root = etree.fromstring(
                xml_content,
                parser
            )

        except etree.XMLSyntaxError as ex:

            raise NAVXMLValidationError(
                f"Hibás XML: {ex}"
            ) from ex

        if not schema.validate(root):

            errors = [
                f"{error.line}. sor: {error.message}"
                for error in schema.error_log
            ]

            raise NAVXMLValidationError(
                "NAV XML-sémahiba:\n"
                + "\n".join(errors[:20])
            )

        return True

    def validate_api(self, xml_content):

        return self.validate(
            xml_content,
            "api"
        )

    def validate_invoice_data(self, xml_content):

        return self.validate(
            xml_content,
            "data"
        )

    def check_schemas(self):

        result = {}

        for schema_type in self.SCHEMAS:

            self._load_schema(schema_type)

            result[schema_type] = "OK"

        return result


if __name__ == "__main__":

    validator = NAVXMLValidator()

    try:
        result = validator.check_schemas()

        for name, status in result.items():
            print(f"{name}: {status}")

        print("NAV XSD-k betöltve.")

    except NAVXMLValidationError as ex:
        print(f"HIBA: {ex}")
        raise SystemExit(1)
