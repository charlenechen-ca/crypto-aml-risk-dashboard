import csv

import pytest

from src.clients import ofac
from src.clients.http import SourceError


def test_failed_second_download_preserves_existing_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("KYB_CACHE_DIR", str(tmp_path))
    target = tmp_path / "ofac"
    target.mkdir()
    original = {
        "sdn.csv": b"existing-sdn-snapshot\n",
        "alt.csv": b"existing-alt-snapshot\n",
        "metadata.json": b'{"sha256": "existing"}\n',
    }
    for filename, content in original.items():
        (target / filename).write_bytes(content)

    def fake_download(session, url, destination, timeout=90, max_bytes=50_000_000):
        with open(destination, "w", newline="", encoding="utf-8") as handle:
            if url == ofac.SDN_URL:
                writer = csv.writer(handle)
                for index in range(1000):
                    writer.writerow([str(index), f"ENTITY {index}"] + ["-0-"] * 10)
            else:
                handle.write("incomplete,alias,file\n")

    monkeypatch.setattr(ofac, "_download", fake_download)
    with pytest.raises(SourceError, match="alt.csv validation failed"):
        ofac.refresh_ofac()

    for filename, content in original.items():
        assert (target / filename).read_bytes() == content
