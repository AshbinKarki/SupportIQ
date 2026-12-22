"""Fetch the pinned CC BY 4.0 ticket dataset; local training only, not for display."""
from pathlib import Path
from urllib.request import urlopen

REVISION = "e0bbdcb96c84feaa394aaae9c48f8ba4b818451b"
ROOT = Path(__file__).resolve().parents[1] / "data" / "raw" / "tasksource"

if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    for split in ("train", "test"):
        url = (f"https://huggingface.co/datasets/tasksource/it-support-tickets/resolve/{REVISION}"
               f"/data/{split}-00000-of-00001.parquet")
        with urlopen(url, timeout=60) as response:
            payload = response.read(4_000_001)
        if len(payload) > 4_000_000 or not payload.startswith(b"PAR1") or not payload.endswith(b"PAR1"):
            raise ValueError(f"Unexpected file for {split}")
        target = ROOT / f"{split}.parquet"
        temp = target.with_suffix(".part")
        temp.write_bytes(payload)
        temp.replace(target)
        print(f"{split}: {len(payload)} bytes")
