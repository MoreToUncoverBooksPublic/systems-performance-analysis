"""Two controlled local comparisons, with raw observations and scope."""
import argparse
import gc
import hashlib
import json
import platform
import random
import statistics
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path


def allocation_run(retain):
    owner = []
    readings = []
    tracemalloc.start()
    try:
        gc.collect()
        base = tracemalloc.get_traced_memory()[0]
        for _ in range(4):
            batch = [bytearray(16384) for _ in range(32)]
            if retain:
                owner.extend(batch)
            del batch
            gc.collect()
            readings.append(tracemalloc.get_traced_memory()[0]-base)
    finally:
        tracemalloc.stop()
    return readings


def filesystem_run(directory):
    rng = random.Random(782)
    chunks = [rng.randbytes(4096) for _ in range(128)]
    digest = hashlib.sha256(b"".join(chunks)).digest()
    paths = [directory / f"chunk-{i:03}.bin" for i in range(128)]
    for path,chunk in zip(paths,chunks):
        path.write_bytes(chunk)
    packed = directory / "packed.bin"
    packed.write_bytes(b"".join(chunks))
    groups = {"individual":paths,"packed":[packed]}

    def read_payload(mode):
        acc = hashlib.sha256()
        start = time.perf_counter_ns()
        for p in groups[mode]:
            with p.open("rb") as handle:
                while block := handle.read(4096):
                    acc.update(block)
        assert acc.digest() == digest
        return time.perf_counter_ns()-start

    for mode in groups:
        read_payload(mode)
    results = []
    for i in range(9):
        order=list(groups)
        rng.shuffle(order)
        for mode in order:
            results.append({"pair":i+1,"mode":mode,"ns":read_payload(mode)})
    medians = {mode:statistics.median(r["ns"] for r in results if r["mode"]==mode)/1e6 for mode in groups}
    return {"payload_bytes":524288,"small_files":128,"read_size_bytes":4096,
            "sha256":digest.hex(),"seed":782,"observations":results,"median_ms":medians}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    with tempfile.TemporaryDirectory() as directory:
        data={"python":sys.version.split()[0],"platform":platform.system()+" "+platform.release(),
              "allocation_unit_bytes":16384,"allocations_per_batch":32,
              "traced_live_delta_bytes":{mode:allocation_run(mode=="retain") for mode in ("release","retain")},
              "filesystem":filesystem_run(Path(directory))}
    args.output.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    print(data["traced_live_delta_bytes"], data["filesystem"]["median_ms"])


if __name__=="__main__":
    main()
