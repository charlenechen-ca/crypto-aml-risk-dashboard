"""Official OFAC SDN and alias-file ingestion with atomic local caching."""

import csv
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from src.clients.http import SourceError, build_session
from src.models import SanctionsEntry


SDN_URL = "https://sanctionslistservice.ofac.treas.gov/api/download/sdn.csv"
ALT_URL = "https://sanctionslistservice.ofac.treas.gov/api/download/alt.csv"
SOURCE_PAGE = "https://ofac.treasury.gov/sanctions-list-service"


def cache_path():
    return Path(os.getenv("KYB_CACHE_DIR", ".cache")) / "ofac"


def _clean(value):
    value = value.strip()
    return "" if value == "-0-" else value


def _read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        return [row for row in csv.reader(handle) if row and any(cell.strip() for cell in row)]


def _download(session, url, destination, timeout=90, max_bytes=50_000_000):
    try:
        with session.get(url, timeout=timeout, stream=True) as response:
            if response.status_code != 200:
                raise SourceError(f"OFAC returned HTTP {response.status_code} for {url}.")
            size = 0
            with open(destination, "wb") as handle:
                for chunk in response.iter_content(chunk_size=1024 * 256):
                    if not chunk:
                        continue
                    size += len(chunk)
                    if size > max_bytes:
                        raise SourceError(f"OFAC file exceeded the {max_bytes:,}-byte safety limit.")
                    handle.write(chunk)
    except SourceError:
        raise
    except Exception as error:
        raise SourceError(f"OFAC download failed for {url}: {error}") from error


def refresh_ofac():
    """Download both files before replacing the current cache."""
    target = cache_path()
    target.mkdir(parents=True, exist_ok=True)
    session = build_session()
    session.headers.update({"Accept": "text/csv,*/*"})
    temp_paths = []
    try:
        for filename, url in (("sdn.csv", SDN_URL), ("alt.csv", ALT_URL)):
            descriptor, temp_name = tempfile.mkstemp(prefix=filename, dir=target)
            os.close(descriptor)
            temp_paths.append(temp_name)
            _download(session, url, temp_name)
            rows = _read_csv(temp_name)
            expected = 12 if filename == "sdn.csv" else 5
            valid = [row for row in rows if len(row) == expected]
            minimum = 1000
            if len(valid) < minimum:
                raise SourceError(
                    f"OFAC {filename} validation failed: expected at least {minimum:,} valid rows, got {len(valid):,}."
                )

        # Do not disturb a working cache until both downloads have passed
        # validation. Metadata is written last so provenance follows the pair.
        for filename, temp_name in zip(("sdn.csv", "alt.csv"), temp_paths):
            os.replace(temp_name, target / filename)

        sdn_rows = [row for row in _read_csv(target / "sdn.csv") if len(row) == 12]
        alt_rows = [row for row in _read_csv(target / "alt.csv") if len(row) == 5]
        digest = hashlib.sha256()
        for filename in ("sdn.csv", "alt.csv"):
            digest.update((target / filename).read_bytes())
        metadata = {
            "list": "OFAC Specially Designated Nationals (SDN)",
            "scope": "SDN primary names and aliases; not the non-SDN consolidated list",
            "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source_page": SOURCE_PAGE,
            "source_urls": [SDN_URL, ALT_URL],
            "sha256": digest.hexdigest(),
            "sdn_records": len(sdn_rows),
            "alias_records": len(alt_rows),
        }
        (target / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return metadata
    finally:
        for path in temp_paths:
            if os.path.exists(path):
                os.unlink(path)


def load_metadata():
    path = cache_path() / "metadata.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_entries():
    """Load primary entries and join all published aliases by SDN identifier."""
    target = cache_path()
    if not (target / "sdn.csv").exists() or not (target / "alt.csv").exists():
        return []
    aliases = {}
    for row in _read_csv(target / "alt.csv"):
        if len(row) != 5:
            continue
        name = _clean(row[3])
        if name:
            aliases.setdefault(_clean(row[0]), []).append(name)

    entries = []
    type_names = {"": "Entity", "individual": "Individual", "vessel": "Vessel", "aircraft": "Aircraft"}
    for row in _read_csv(target / "sdn.csv"):
        if len(row) != 12:
            continue
        uid = _clean(row[0])
        raw_type = _clean(row[2])
        entries.append(
            SanctionsEntry(
                uid=uid,
                name=_clean(row[1]),
                entry_type=type_names.get(raw_type, raw_type.title()),
                program=_clean(row[3]),
                remarks=_clean(row[11]),
                aliases=tuple(aliases.get(uid, [])),
            )
        )
    return entries
