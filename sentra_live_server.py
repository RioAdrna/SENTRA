import argparse
import json
import time
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlparse

import cv2
from ultralytics import YOLO


ROOT = Path(__file__).resolve().parent
PPE_LABELS = {"Hardhat", "Mask", "NO-Hardhat", "NO-Mask", "NO-Safety Vest", "Safety Vest"}
DISPLAY_LABELS = {
    "Person": "Orang",
    "Hardhat": "Helm",
    "Safety Vest": "Rompi",
    "Mask": "Masker",
    "NO-Hardhat": "Tanpa Helm",
    "NO-Safety Vest": "Tanpa Rompi",
    "NO-Mask": "Tanpa Masker",
}


BOX_COLORS = {
    "Person": (255, 0, 255),
    "Hardhat": (0, 215, 255),
    "Safety Vest": (0, 220, 80),
    "Mask": (255, 150, 0),
    "NO-Hardhat": (0, 80, 255),
    "NO-Safety Vest": (0, 0, 255),
    "NO-Mask": (80, 0, 255),
}


class LiveDetector:
    def __init__(self, model_path, video_path, conf=0.25, imgsz=640, detect_every=1, stream_fps=10):
        self.model = YOLO(str(model_path))
        self.video_path = str(video_path)
        self.conf = conf
        self.imgsz = imgsz
        self.detect_every = max(1, detect_every)
        self.stream_fps = max(4, min(stream_fps, 18))
        self.lock = Lock()
        self.latest_state = self._empty_state("Starting live detector")

    def _empty_state(self, status):
        return {
            "status": status,
            "time": time.strftime("%H:%M:%S"),
            "detections": [],
            "metrics": {
                "person": 0,
                "compliance": 0,
                "violation": 0,
                "confidence": 0,
                "hardhat": 0,
                "vest": 0,
                "mask": 0,
                "noHardhat": 0,
                "noVest": 0,
                "noMask": 0,
            },
        }

    def get_state(self):
        with self.lock:
            return json.loads(json.dumps(self.latest_state))

    def update_state(self, detections):
        ppe = [item for item in detections if item["label"] in PPE_LABELS or item["label"] == "Person"]
        hardhat = sum(1 for item in ppe if item["label"] == "Hardhat")
        vest = sum(1 for item in ppe if item["label"] == "Safety Vest")
        mask = sum(1 for item in ppe if item["label"] == "Mask")
        no_hardhat = sum(1 for item in ppe if item["label"] == "NO-Hardhat")
        no_vest = sum(1 for item in ppe if item["label"] == "NO-Safety Vest")
        no_mask = sum(1 for item in ppe if item["label"] == "NO-Mask")
        violation = sum(1 for item in ppe if item["label"].startswith("NO-"))
        ppe_total = hardhat + vest + mask + no_hardhat + no_vest + no_mask
        confidence = sum(item["confidence"] for item in ppe) / max(1, len(ppe))

        state = {
            "status": "Inferensi langsung",
            "time": time.strftime("%H:%M:%S"),
            "detections": ppe,
            "metrics": {
                "person": sum(1 for item in ppe if item["label"] == "Person"),
                "compliance": round(((hardhat + vest + mask) / max(1, ppe_total)) * 100),
                "violation": violation,
                "confidence": round(confidence, 2),
                "hardhat": hardhat,
                "vest": vest,
                "mask": mask,
                "noHardhat": no_hardhat,
                "noVest": no_vest,
                "noMask": no_mask,
            },
        }

        with self.lock:
            self.latest_state = state

    def predict(self, frame):
        result = self.model.predict(frame, conf=self.conf, imgsz=self.imgsz, verbose=False)[0]
        detections = []

        for box in result.boxes:
            class_id = int(box.cls[0].item())
            label = self.model.names[class_id]
            confidence = float(box.conf[0].item())
            x1, y1, x2, y2 = [int(value) for value in box.xyxy[0].tolist()]
            detections.append({
                "label": label,
                "display_label": DISPLAY_LABELS.get(label, label),
                "confidence": round(confidence, 4),
                "box": [x1, y1, x2, y2],
            })

        self.update_state(detections)
        return detections

    def draw(self, frame, detections):
        for item in detections:
            label = item["label"]
            if label not in PPE_LABELS and label != "Person":
                continue

            x1, y1, x2, y2 = item["box"]
            violation = label.startswith("NO-")
            color = BOX_COLORS.get(label, (255, 255, 255))
            thickness = 4 if violation else 3
            caption = f"{DISPLAY_LABELS.get(label, label)} {item['confidence']:.2f}"

            if violation:
                overlay = frame.copy()
                cv2.rectangle(overlay, (x1, y1), (x2, y2), color, -1)
                frame = cv2.addWeighted(overlay, 0.12, frame, 0.88, 0)

            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 0), thickness + 3)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
            text_size, _ = cv2.getTextSize(caption, cv2.FONT_HERSHEY_SIMPLEX, 0.52, 1)
            label_y = max(0, y1 - text_size[1] - 10)
            cv2.rectangle(
                frame,
                (x1 - 1, label_y - 1),
                (x1 + text_size[0] + 13, label_y + text_size[1] + 11),
                (0, 0, 0),
                -1,
            )
            cv2.rectangle(frame, (x1, label_y), (x1 + text_size[0] + 12, label_y + text_size[1] + 10), color, -1)
            cv2.putText(
                frame,
                caption,
                (x1 + 6, label_y + text_size[1] + 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.52,
                (0, 0, 0),
                1,
                cv2.LINE_AA,
            )

        cv2.putText(frame, "SENTRA / DETEKSI APD LANGSUNG", (14, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (255, 255, 255), 2)
        cv2.putText(frame, time.strftime("%H:%M:%S"), (14, 56), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255, 255, 255), 2)
        return frame

    def stream(self):
        capture = cv2.VideoCapture(self.video_path)
        if not capture.isOpened():
            self.latest_state = self._empty_state(f"Cannot open source: {self.video_path}")
            return

        frame_delay = 1 / self.stream_fps
        detections = []
        frame_index = 0

        while True:
            ok, frame = capture.read()
            if not ok:
                capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                frame_index = 0
                continue

            start = time.perf_counter()
            if frame_index % self.detect_every == 0:
                detections = self.predict(frame)

            rendered = self.draw(frame.copy(), detections)
            ok, jpeg = cv2.imencode(".jpg", rendered, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
            if ok:
                yield jpeg.tobytes()

            elapsed = time.perf_counter() - start
            if elapsed < frame_delay:
                time.sleep(frame_delay - elapsed)

            frame_index += 1


def make_handler(detector):
    class SentraHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(ROOT), **kwargs)

        def log_message(self, format, *args):
            print(f"{self.address_string()} - {format % args}")

        def do_GET(self):
            parsed = urlparse(self.path)

            if parsed.path == "/api/live/state":
                self.send_json(detector.get_state())
                return

            if parsed.path == "/api/live.mjpeg":
                self.send_response(HTTPStatus.OK)
                self.send_header("Age", "0")
                self.send_header("Cache-Control", "no-cache, private")
                self.send_header("Pragma", "no-cache")
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=sentra")
                self.end_headers()

                try:
                    for frame in detector.stream():
                        self.wfile.write(b"--sentra\r\n")
                        self.wfile.write(b"Content-Type: image/jpeg\r\n")
                        self.wfile.write(f"Content-Length: {len(frame)}\r\n\r\n".encode("ascii"))
                        self.wfile.write(frame)
                        self.wfile.write(b"\r\n")
                except (BrokenPipeError, ConnectionResetError):
                    return
                return

            if parsed.path == "/api/config":
                query = parse_qs(parsed.query)
                self.send_json({"source": detector.video_path, "query": query})
                return

            super().do_GET()

        def send_json(self, payload):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return SentraHandler


def parse_args():
    parser = argparse.ArgumentParser(description="Jalankan dashboard deteksi APD Sentra.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5501)
    parser.add_argument("--model", default="models/best.pt")
    parser.add_argument("--source", default="assets/cctv_apd.mp4")
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--detect-every", type=int, default=1)
    parser.add_argument("--stream-fps", type=int, default=10)
    return parser.parse_args()


def main():
    args = parse_args()
    detector = LiveDetector(
        ROOT / args.model,
        ROOT / args.source,
        conf=args.conf,
        imgsz=args.imgsz,
        detect_every=args.detect_every,
        stream_fps=args.stream_fps,
    )
    server = ThreadingHTTPServer((args.host, args.port), make_handler(detector))
    print(f"Dashboard Sentra: http://{args.host}:{args.port}/index.html")
    print(f"Endpoint siaran: http://{args.host}:{args.port}/api/live.mjpeg")
    server.serve_forever()


if __name__ == "__main__":
    main()
