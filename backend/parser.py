import json
import zipfile
from datetime import date
from pathlib import Path
import xml.etree.ElementTree as ET  

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from models import CPEEntry


NS_CPE   = "http://cpe.mitre.org/dictionary/2.0"
NS_CPE23 = "http://scap.nist.gov/schema/cpe-extension/2.3"
NS_XML   = "http://www.w3.org/XML/1998/namespace"


T_ITEM  = f"{{{NS_CPE}}}cpe-item"
T_TITLE = f"{{{NS_CPE}}}title"
T_REFS  = f"{{{NS_CPE}}}references"
T_REF   = f"{{{NS_CPE}}}reference"
T_C23   = f"{{{NS_CPE23}}}cpe23-item"
T_DEP   = f"{{{NS_CPE23}}}deprecation"   
T_LANG  = f"{{{NS_XML}}}lang"

BATCH_SIZE = 1000


async def ingest_from_file(xml_path: str, db: AsyncSession, status_cb=None) -> dict:
    """
    Parses the CPE XML file and bulk-inserts into the database.
    Accepts .xml or .zip files.
    """
    async def log(msg: str):
        print(msg, flush=True)
        if status_cb:
            await status_cb(msg)

    # Handle zip input — extract XML first
    actual_path = xml_path
    if xml_path.lower().endswith(".zip"):
        await log(f"Extracting XML from zip: {xml_path}")
        with zipfile.ZipFile(xml_path) as zf:
            xml_names = [n for n in zf.namelist() if n.endswith(".xml")]
            if not xml_names:
                raise ValueError("No .xml file found inside the zip.")
            out_dir = Path(xml_path).parent
            zf.extract(xml_names[0], out_dir)
            actual_path = str(out_dir / xml_names[0])
        await log(f"Extracted to: {actual_path}")

    await log("Clearing existing rows from database...")
    await db.execute(text("DELETE FROM cpe_entries"))
    await db.commit()

    await log(f"Streaming XML: {actual_path}")
    await log("This may take a few minutes for the full 1.4M entry file...")

    context        = ET.iterparse(actual_path, events=("start", "end"))
    root           = None
    batch          = []
    total_inserted = 0

    for event, elem in context:
        if event == "start" and root is None:
            root = elem
            continue
        if event != "end" or elem.tag != T_ITEM:
            continue

        record = _parse_element(elem)
        if record:
            batch.append(CPEEntry(**record))

        root.clear()  

        if len(batch) >= BATCH_SIZE:
            db.add_all(batch)
            await db.commit()
            total_inserted += len(batch)
            batch = []
            if total_inserted % 50_000 == 0:
                await log(f"  Inserted {total_inserted:,} rows...")

    if batch:
        db.add_all(batch)
        await db.commit()
        total_inserted += len(batch)

    await log(f"Done. Total rows inserted: {total_inserted:,}")
    return {"status": "success", "total_inserted": total_inserted}


def _parse_element(elem) -> dict | None:
    try:

        cpe_22_uri = elem.get("name")

        is_deprecated = elem.get("deprecated", "false").lower() == "true"
        dep_22 = _parse_date(elem.get("deprecation_date")) if is_deprecated else None

        title = None
        for t in elem.findall(T_TITLE):
            if t.get(T_LANG) == "en-US":
                title = t.text
                break
            if title is None:
                title = t.text

        cpe_23_uri = None
        dep_23     = None
        c23 = elem.find(T_C23)
        if c23 is not None:
            cpe_23_uri = c23.get("name")

            dep_elem = c23.find(T_DEP)
            if dep_elem is not None:
                dep_23 = _parse_date(dep_elem.get("date"))

        refs = []
        refs_elem = elem.find(T_REFS)
        if refs_elem is not None:
            refs = [r.get("href") for r in refs_elem.findall(T_REF) if r.get("href")]

        return {
            "cpe_title":               title,
            "cpe_22_uri":              cpe_22_uri,
            "cpe_23_uri":              cpe_23_uri,
            "reference_links":         json.dumps(refs),
            "cpe_22_deprecation_date": dep_22,
            "cpe_23_deprecation_date": dep_23,
        }

    except Exception as e:
        print(f"Warning: skipped malformed <cpe-item>: {e}")
        return None


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return None
