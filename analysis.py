import cv2
from ultralytics import YOLO
import tempfile
import pandas as pd
from collections import defaultdict, deque
import numpy as np
import math

# Konfigurasi deteksi objek
PERSON_CLASS = 0
CHAIR_CLASS = 56
DESK_CLASSES = [60, 61, 62]

# Threshold aktivitas kerja
WORKSTATION_PROXIMITY_THRESHOLD = 200  # Slightly increased for better coverage
MIN_WORK_AREA_TIME = 1.5
MICRO_MOVEMENT_MIN = 2  # Lower threshold
MICRO_MOVEMENT_MAX = 50  # Higher threshold for more sensitive detection
MAJOR_MOVEMENT_THRESHOLD = 80
SITTING_ASPECT_RATIO_MIN = 0.4  # More lenient
SITTING_ASPECT_RATIO_MAX = 2.0  # More lenient
MOVEMENT_HISTORY_SIZE = 30
STATUS_CHANGE_COOLDOWN = 0.5
STATUS_CONFIDENCE_THRESHOLD = 1  # Lowered - easier to classify as working


def center(box):
    """Hitung koordinat tengah bounding box."""
    x1, y1, x2, y2 = box
    return ((x1 + x2) / 2, (y1 + y2) / 2)


def euclidean(p1, p2):
    """Hitung jarak Euclidean antara dua titik."""
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)


def is_sitting_posture(box):
    """Deteksi postur duduk berdasarkan aspect ratio."""
    x1, y1, x2, y2 = box
    width = x2 - x1
    height = y2 - y1
    if width == 0:
        return False
    aspect_ratio = height / width
    return SITTING_ASPECT_RATIO_MIN < aspect_ratio < SITTING_ASPECT_RATIO_MAX


def detect_work_areas(furniture_boxes):
    """Tentukan area kerja dari lokasi furniture."""
    return [center(box) for box in furniture_boxes]


class WorkerTracker:
    """Track status worker dengan multi-factor analysis."""
    
    def __init__(self):
        self.position_history = defaultdict(lambda: deque(maxlen=MOVEMENT_HISTORY_SIZE))
        self.in_work_area_time = defaultdict(float)
        self.last_status = {}
        self.confidence_buffer = defaultdict(float)
    
    def analyze_movement(self, person_id):
        """Analisis pola gerakan worker."""
        if len(self.position_history[person_id]) < 5:
            return "unknown", 0, 0
        
        positions = list(self.position_history[person_id])
        movements = [euclidean(positions[i], positions[i-1]) for i in range(1, len(positions))]
        
        avg_movement = np.mean(movements)
        std_movement = np.std(movements)
        
        if MICRO_MOVEMENT_MIN < avg_movement < MICRO_MOVEMENT_MAX:
            consistency = 1.0 if std_movement < 15 else 0.6
            return "micro", avg_movement, consistency
        elif avg_movement > MAJOR_MOVEMENT_THRESHOLD:
            return "major", avg_movement, 0
        else:
            return "static", avg_movement, 0
    
    def is_in_work_area(self, person_center, work_areas):
        """Check apakah worker dekat dengan workstation."""
        if not work_areas:
            return False, float('inf')
        
        min_distance = min(euclidean(person_center, area) for area in work_areas)
        return min_distance < WORKSTATION_PROXIMITY_THRESHOLD, min_distance
    
    def _calculate_work_score(self, is_sitting, in_work_area, movement_type):
        """Hitung skor aktivitas kerja."""
        work_score = 0
        
        # Primary factor: Location near workstation (40% importance)
        if in_work_area:
            work_score += 5  # Increased from 4
            # Posture factor (30% importance)
            if is_sitting:
                work_score += 3  # Increased from 2
            else:
                work_score += 1  # Standing at desk
            # Movement factor (30% importance)
            if movement_type == "micro":
                work_score += 3  # Increased from 2 - micro movement = actively working
            elif movement_type == "static" and is_sitting:
                work_score += 1  # Sitting still at desk
        else:
            # Far from workstation
            work_score -= 5
        
        # Penalize major movement (likely moving away from work)
        if movement_type == "major":
            work_score -= 3  # Increased penalty
        
        return work_score
    
    def _apply_hysteresis_and_determine_status(self, person_id, work_score, dt):
        """Tentukan status dengan hysteresis."""
        if work_score >= STATUS_CONFIDENCE_THRESHOLD:
            status_candidate = "Bekerja"
        elif work_score <= -2:
            status_candidate = "Istirahat"
        else:
            status_candidate = self.last_status.get(person_id, "Istirahat")
        
        if person_id not in self.last_status:
            return status_candidate
        
        if status_candidate == self.last_status[person_id]:
            self.confidence_buffer[person_id] = 0
            return status_candidate
        
        self.confidence_buffer[person_id] += dt
        if self.confidence_buffer[person_id] >= STATUS_CHANGE_COOLDOWN:
            self.confidence_buffer[person_id] = 0
            return status_candidate
        
        return self.last_status[person_id]
    
    def determine_status(self, person_id, person_box, work_areas, dt):
        """Tentukan status worker."""
        p_center = center(person_box)
        self.position_history[person_id].append(p_center)
        
        is_sitting = is_sitting_posture(person_box)
        in_work_area, distance_to_area = self.is_in_work_area(p_center, work_areas)
        movement_type, movement_value, consistency = self.analyze_movement(person_id)
        
        if in_work_area:
            self.in_work_area_time[person_id] += dt
        else:
            self.in_work_area_time[person_id] = 0
        
        work_score = self._calculate_work_score(is_sitting, in_work_area, movement_type)
        status = self._apply_hysteresis_and_determine_status(person_id, work_score, dt)
        self.last_status[person_id] = status
        
        return status, {
            'sitting': is_sitting,
            'in_work_area': in_work_area,
            'distance': round(distance_to_area, 1),
            'movement': movement_type,
            'movement_val': round(movement_value, 2),
            'work_score': work_score
        }


def process_video(video_path):
    """Process video dan analisis produktivitas worker."""
    model = YOLO("yolov8n.pt")
    tracker = WorkerTracker()
    
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise IOError(f"Gagal membuka video: {video_path}")
    
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    dt = 1 / fps if fps > 0 else 0.033
    
    output_path = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4").name
    out = cv2.VideoWriter(
        output_path,
        cv2.VideoWriter_fourcc(*"avc1"),
        fps,
        (width, height)
    )
    
    work_time = defaultdict(float)
    rest_time = defaultdict(float)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        result = model.track(
            frame,
            persist=True,
            classes=[0, CHAIR_CLASS] + DESK_CLASSES,
            verbose=False
        )[0]
        
        furniture = []
        persons = []
        
        if result.boxes is not None:
            for detection in result.boxes.cpu():
                class_id = int(detection.cls[0])
                bbox = detection.xyxy[0].numpy()
                
                if class_id in [CHAIR_CLASS] + DESK_CLASSES:
                    furniture.append(bbox)
                
                if class_id == 0 and detection.id is not None:
                    person_id = int(detection.id[0])
                    persons.append((person_id, bbox))
        
        work_areas = detect_work_areas(furniture)
        
        for area in work_areas:
            cv2.circle(frame, (int(area[0]), int(area[1])), 150, (255, 255, 0), 2)
        
        for person_id, person_bbox in persons:
            status, debug_info = tracker.determine_status(
                person_id, person_bbox, work_areas, dt
            )
            
            if status == "Bekerja":
                work_time[person_id] += dt
                color = (0, 255, 0)
            else:
                rest_time[person_id] += dt
                color = (0, 0, 255)
            
            x1, y1, x2, y2 = map(int, person_bbox)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            
            label = f"Pekerja-{person_id}: {status}"
            cv2.putText(
                frame, label, (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2
            )
        
        out.write(frame)
    
    cap.release()
    out.release()
    
    summary_df = _create_summary_table(work_time, rest_time)
    return output_path, summary_df


def _create_summary_table(work_time, rest_time):
    """Buat tabel ringkasan hasil analisis."""
    data = []
    
    for worker_id in sorted(set(work_time.keys()) | set(rest_time.keys())):
        w = work_time.get(worker_id, 0)
        r = rest_time.get(worker_id, 0)
        total = w + r
        productivity_pct = (w / total * 100) if total > 0 else 0
        
        data.append({
            "ID Pekerja": f"Pekerja-{worker_id}",
            "Waktu Kerja (detik)": round(w, 2),
            "Waktu Istirahat (detik)": round(r, 2),
            "Total (detik)": round(total, 2),
            "Produktivitas (%)": round(productivity_pct, 1)
        })
    
    return pd.DataFrame(data)

