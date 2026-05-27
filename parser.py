import hashlib
import json
import logging
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def _extract_field(element, field: dict) -> str | None:
    attr = field.get("attr", "text")
    try:
        if attr == "text":
            return element.get_text(strip=True)
        return element.get(attr, "").strip()
    except Exception:
        return None


def parse_pages(html_pages: list[str], site_config: dict) -> list[dict]:
    """
    Parse list of HTML pages using field selectors from site config.
    Returns list of record dicts with a content_hash for dedup.
    """
    fields = site_config["fields"]
    # Determine the "root" selector from the first field's parent container
    # We derive it from the wait_for_selector
    container_selector = site_config.get("wait_for_selector")
    records = []

    for html in html_pages:
        soup = BeautifulSoup(html, "html.parser")
        containers = soup.select(container_selector) if container_selector else [soup]

        for container in containers:
            record = {}
            for field in fields:
                name = field["name"]
                sel = field["selector"]
                multiple = field.get("multiple", False)

                # Try within container first, fallback to full soup
                elements = container.select(sel)
                if not elements and container is not soup:
                    elements = soup.select(sel)

                if multiple:
                    record[name] = json.dumps([_extract_field(el, field) for el in elements])
                elif elements:
                    record[name] = _extract_field(elements[0], field)
                else:
                    record[name] = None

            if any(v for v in record.values() if v):
                record["content_hash"] = _hash_record(record)
                records.append(record)

    logger.info(f"Parsed {len(records)} records from {len(html_pages)} pages")
    return records


def _hash_record(record: dict) -> str:
    content = json.dumps({k: v for k, v in sorted(record.items()) if k != "content_hash"}, sort_keys=True)
    return hashlib.sha256(content.encode()).hexdigest()
