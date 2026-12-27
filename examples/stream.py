"""Run with python -m examples.stream path/to/video.mp4 after installing OpenCV."""
import sys
import cv2
from framegate import Stream

reader = cv2.VideoCapture(sys.argv[1])
if not reader.isOpened():
    raise SystemExit("Cannot open video")
stream = Stream(12, tile=(64, 64))
try:
    while True:
        ok, frame = reader.read()
        if not ok:
            break
        result = stream.push(frame)
        if result is not None:
            print(result.count, result.rect, "active tiles", (result.tiles[..., 0] > 0).sum())
finally:
    reader.release()
