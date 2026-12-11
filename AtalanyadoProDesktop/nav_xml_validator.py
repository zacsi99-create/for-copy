from pathlib import Path
from lxml import etree


class NAVXMLValidationError(Exception):
    pass


class NAVXMLValidator:

    XSD_NS = "http://www.w3.org/2001/XMLSchema"

    SCHEMAS = {
        "api": "invoiceApi.xsd",
        "data": "invoiceData.xsd",
        "base": "invoiceBase.xsd"
    }

    NAMESPACES = {
        "http://schemas.nav.gov.hu/NTCA/1.0/common":
            "common.xsd",
        "http://schemas.nav.gov.hu/OSA/3.0/base":
            "invoiceBase.xsd",
        "http://schemas.nav.gov.hu/OSA/3.0/data":
            "invoiceData.xsd"
    }

    def __init__(self, schema_dir=None):

        if schema_dir is None:
            schema_dir = (
                Path(__file__).resolve().parent
                / "nav_schemas"
            )

        self.schema_dir = Path(schema_dir).resolve()
        self._cache = {}

    def _schema_path(self, name):

        path = self.schema_dir / name

        if not path.is_file():
            raise NAVXMLValidationError(
                f"Hiányzó NAV XSD: {path}"
            )

        return path

    def _load_schema(self, schema_type):

        if schema_type in self._cache:
            return self._cache[schema_type]

        if schema_type not in self.SCHEMAS:
            raise NAVXMLValidationError(
                f"Ismeretlen sématípus: {schema_type}"
            )

        schema_file = self._schema_path(
            self.SCHEMAS[schema_type]
        )

        parser = etree.XMLParser(
            resolve_entities=False,
            no_network=True,
            load_dtd=False
        )

        try:
            document = etree.parse(
                str(schema_file),
                parser
            )

            # A NAV XSD-k namespace-alapú importokat
            # tartalmazhatnak schemaLocation nélkül.
            # Ezeket csak a memóriában egészítjük ki.

            imports = document.xpath(
                "//xs:import",
                namespaces={
                    "xs": self.XSD_NS
                }
            )

            for item in imports:

                namespace = item.get("namespace")

                if namespace not in self.NAMESPACES:
                    continue

                if item.get("schemaLocation"):
                    continue

                imported_name = self.NAMESPACES[
                    namespace
                ]

                self._schema_path(imported_name)

                item.set(
                    "schemaLocation",
                    imported_name
                )

            schema = etree.XMLSchema(document)

            self._cache[schema_type] = schema

            return schema

        except (etree.XMLSyntaxError, etree.XMLSchemaParseError) as ex:
            raise NAVXMLValidationError(
                f"NAV XSD betöltési hiba: {ex}"
            ) from ex

    def validate(self, xml_content, schema_type="api"):

        schema = self._load_schema(schema_type)

        parser = etree.XMLParser(
            resolve_entities=False,
            no_network=True,
            load_dtd=False,
            huge_tree=False
        )

        try:
            if isinstance(xml_content, str):
                xml_content = xml_content.encode("utf-8")

            document = etree.fromstring(
                xml_content,
                parser
            )

        except etree.XMLSyntaxError as ex:
            raise NAVXMLValidationError(
                f"Érvénytelen XML: {ex}"
            ) from ex

        if not schema.validate(document):

            errors = []

            for error in schema.error_log:
                errors.append(
                    f"{error.line}. sor: {error.message}"
                )

            raise NAVXMLValidationError(
                "NAV XML-sémahiba:\n"
                + "\n".join(errors[:20])
            )

        return True

    def validate_api(self, xml_content):
        return self.validate(xml_content, "api")

    def validate_invoice_data(self, xml_content):
        return self.validate(xml_content, "data")
