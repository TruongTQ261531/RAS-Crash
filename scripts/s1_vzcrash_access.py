"""S1 authorized access probe. No row reads, training, or test access.
Only public-safe technical metadata is printed. Never print credentials,
identity, URLs with signatures, exception bodies, or raw records.
"""
import json
import os
import sys
from huggingface_hub import HfApi, HfFileSystem
import pyarrow.parquet as pq

REPO = "vzc-research-chapter/VZCrash"
FILES = (
    "data/train-00000-of-00011.parquet",
    "data/validation-00000-of-00003.parquet",
)

def main():
    token = os.environ.get("HF_TOKEN")
    if not token:
        print("HF_TOKEN is missing or unavailable in this workflow.")
        return 2
    try:
        api = HfApi(token=token)
        info = api.dataset_info(REPO, token=token)
        revision = info.sha
        if not revision:
            print("Dataset revision unavailable.")
            return 3
        fs = HfFileSystem(token=token)
        result = {"dataset": REPO, "revision": revision, "files": []}
        for name in FILES:
            # Read the Parquet footer through authenticated range reads.
            # No data rows are extracted or printed.
            with fs.open(f"datasets/{REPO}@{revision}/{name}", "rb",
                         block_size=65536, cache_type="none") as handle:
                parquet = pq.ParquetFile(handle)
                result["files"].append({
                    "file": name,
                    "rows": parquet.metadata.num_rows,
                    "row_groups": parquet.metadata.num_row_groups,
                    "fields": [{"name": field.name, "type": str(field.type)}
                               for field in parquet.schema_arrow],
                })
        print(json.dumps(result, indent=2))
        print("AUTHORIZED_READ_OK: train and validation Parquet footers read; no test accessed.")
        return 0
    except Exception as exc:
        response = getattr(exc, "response", None)
        status = getattr(response, "status_code", None)
        # Do not print exception text because it could contain signed URLs.
        print("READ_NOT_VERIFIED:", type(exc).__name__, "HTTP", status)
        print("If access is denied, confirm the dataset card access grant and token read scope.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
