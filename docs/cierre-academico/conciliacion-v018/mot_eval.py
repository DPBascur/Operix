"""Prueba académica local del adaptador Operix con detecciones públicas FRCNN."""
import argparse
from collections import defaultdict
from configparser import ConfigParser
import csv
from hashlib import sha256
import importlib.metadata
from pathlib import Path
import sys
from zipfile import ZipFile


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("mode", choices=("track", "score"))
parser.add_argument("workspace", type=Path, help="Directorio de trabajo externo, con MOT17Labels.zip")
args = parser.parse_args()
ROOT = args.workspace.resolve()
assert ROOT != Path(__file__).resolve().parent
sequences = ("MOT17-02-FRCNN", "MOT17-05-FRCNN")
TRACKEVAL_SHA = "12c8791b303e0a0b50f753af204249e622d0281a"
sys.path.insert(0, str(ROOT / f"TrackEval-{TRACKEVAL_SHA}"))


def track_sequence(sequence: str):
    from operix_engine.byte_tracker import ByteTracker
    from operix_engine.detection import BoundingBox, Detection

    source = ROOT / "official" / sequence
    settings = ConfigParser()
    settings.read(source / "seqinfo.ini")
    frames = settings.getint("Sequence", "seqLength")
    by_frame = defaultdict(list)
    with (source / "det/det.txt").open() as records:
        for frame, _, x, y, width, height, score in csv.reader(records):
            x, y, width, height, score = map(float, (x, y, width, height, score))
            bounds = BoundingBox(max(0, x), max(0, y), max(0, x + width), max(0, y + height))
            by_frame[int(frame)].append(Detection(0, "person", score, bounds))
    tracker = ByteTracker()
    output = ROOT / "trackers/operix/data" / f"{sequence}.txt"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="") as handle:
        writer = csv.writer(handle)
        for frame in range(1, frames + 1):
            tracks = tracker.update(tuple(by_frame[frame]))
            assert len(tracks) == len({track.track_id for track in tracks})
            for track in tracks:
                box = track.bounding_box
                writer.writerow([frame, track.track_id, box.x_min, box.y_min,
                                 box.x_max-box.x_min, box.y_max-box.y_min,
                                 track.confidence, -1, -1, -1])
    return frames


lengths = dict(zip(sequences, (600, 837), strict=True))
if args.mode == "track":
    archive = ROOT / "MOT17Labels.zip"
    digest = sha256(archive.read_bytes()).hexdigest()
    if digest != "0aa79322e91583369f42f17c4d79a0b145380d8732487bba59272048dc82b2b9":
        raise ValueError("MOT17Labels.zip no coincide con el archivo evaluado")
    with ZipFile(archive) as data_zip:
        for sequence in sequences:
            for name in ("seqinfo.ini", "det/det.txt", "gt/gt.txt"):
                target = ROOT / "official" / sequence / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data_zip.read(f"train/{sequence}/{name}"))

    from operix_engine.byte_tracker import ByteTrackConfig

    assert {seq: track_sequence(seq) for seq in sequences} == lengths
    print("ByteTrack default:", ByteTrackConfig(), "Ultralytics:", importlib.metadata.version("ultralytics"))
    sys.exit(0)

import numpy as np
# TrackEval uses legacy aliases. Restore their original built-in types only here.
np.float = float
np.int = int
import trackeval
import scipy

data = trackeval.datasets.MotChallenge2DBox({
    "GT_FOLDER": str(ROOT / "official"), "TRACKERS_FOLDER": str(ROOT / "trackers"),
    "TRACKERS_TO_EVAL": ["operix"], "SPLIT_TO_EVAL": "train",
    "SEQ_INFO": lengths, "SKIP_SPLIT_FOL": True, "DO_PREPROC": True, "PRINT_CONFIG": False,
})
evaluator = trackeval.Evaluator({
    "PRINT_CONFIG": False, "PRINT_RESULTS": True, "PRINT_ONLY_COMBINED": False,
    "DISPLAY_LESS_PROGRESS": True, "OUTPUT_DETAILED": True, "PLOT_CURVES": False,
    "LOG_ON_ERROR": None,
})
metrics = [trackeval.metrics.HOTA(), trackeval.metrics.CLEAR(), trackeval.metrics.Identity()]
results, messages = evaluator.evaluate([data], metrics)
assert all(message == "Success" for trackers in messages.values() for message in trackers.values())
print("TrackEval:", TRACKEVAL_SHA, "frames:", lengths, "NumPy:", np.__version__, "SciPy:", scipy.__version__)
