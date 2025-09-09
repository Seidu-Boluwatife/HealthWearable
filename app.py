"""
import time
import csv
import random
import requests
from datetime import datetime
from max30102 import heartrate_monitor

# -------------------------------
# CONFIGURATION
# -------------------------------
BACKEND_URL = "http://172.16.121.198:5000/api/vitals"  # Replace with your backend
DEVICE_ID = "wearable_001"
CSV_FILE = "vitals_log.csv"
SENSOR_LOOP_DELAY = 2  # seconds

# -------------------------------
# Initialize Heart Rate Monitor
# -------------------------------
hr_monitor = heartrate_monitor.HeartRateMonitor(print_result=True)
hr_monitor.start_sensor()
time.sleep(2)  # Allow initial readings

# -------------------------------
# Initialize CSV
# -------------------------------
try:
    with open(CSV_FILE, "x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "BPM", "SpO2", "Motion"])
except FileExistsError:
    pass  # file already exists

# -------------------------------
# Motion simulation
# -------------------------------
def get_motion_state():
    states = ["Resting", "Walking", "Active"]
    weights = [0.5, 0.35, 0.15]
    return random.choices(states, weights)[0]

# -------------------------------
# Send data to backend
# -------------------------------
def send_to_backend(data):
    try:
        response = requests.post(BACKEND_URL, json=data, timeout=5)
        if response.ok:
            print("✓ Data sent to backend successfully")
        else:
            print("✗ Backend error:", response.status_code)
    except Exception as e:
        print("✗ Failed to send data:", e)

# -------------------------------
# Main loop
# -------------------------------
print("Starting Health Vitals Monitor (Ctrl+C to stop)...\n")

try:
    while True:
        bpm = hr_monitor.bpm
        spo2 = getattr(hr_monitor, "spo2", 0)
        motion = get_motion_state()

        # Display in terminal
        print(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
              f"BPM: {bpm:.1f} | SpO2: {spo2:.1f}% | Motion: {motion}")

        # Log to CSV
        with open(CSV_FILE, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([datetime.now(), bpm, spo2, motion])

        # Prepare data for backend
        backend_data = {
            "device_id": DEVICE_ID,
            "current_bpm": round(bpm, 1),
            "current_spo2": round(spo2, 1),
            "motion_state": motion,
            "timestamp": time.time()
        }

        # Send to backend
        send_to_backend(backend_data)

        time.sleep(SENSOR_LOOP_DELAY)

except KeyboardInterrupt:
    print("\nStopping sensor...")
    hr_monitor.stop_sensor()
    print("Sensor stopped.")

"""
'''
import time
import csv
import requests
from datetime import datetime
from collections import deque
from max30102 import heartrate_monitor

# -------------------------------
# CONFIGURATION
# -------------------------------
BACKEND_URL = "http://172.16.121.198:5000/api/vitals"
DEVICE_ID = "wearable_001"
CSV_FILE = "vitals_log.csv"
READING_DURATION = 30  # seconds for accurate reading
UPDATE_INTERVAL = 0.5  # send updates every 0.5 seconds

# -------------------------------
# Sensor Filter Class
# -------------------------------
class SensorFilter:
    def __init__(self, window_size=5):
        self.bpm_buffer = deque(maxlen=window_size)
        self.spo2_buffer = deque(maxlen=window_size)
        self.all_bpm_readings = []
        self.all_spo2_readings = []
        self.reading_start_time = None
        
    def is_valid_reading(self, bpm, spo2):
        """Validate sensor readings"""
        if bpm is None or spo2 is None:
            return False
        if bpm < 40 or bpm > 200:
            return False
        if spo2 < 70 or spo2 > 100:
            return False
        return True
    
    def add_reading(self, bpm, spo2):
        """Add reading to buffer"""
        if self.is_valid_reading(bpm, spo2):
            self.bpm_buffer.append(bpm)
            self.spo2_buffer.append(spo2)
            self.all_bpm_readings.append(bpm)
            self.all_spo2_readings.append(spo2)
            
            if self.reading_start_time is None:
                self.reading_start_time = time.time()
            return True
        return False
    
    def get_current_smoothed(self):
        """Get smoothed values from short buffer (real-time)"""
        if not self.bpm_buffer or not self.spo2_buffer:
            return None, None
        return (
            round(sum(self.bpm_buffer) / len(self.bpm_buffer), 1),
            round(sum(self.spo2_buffer) / len(self.spo2_buffer), 1)
        )
    
    def get_final_average(self):
        """Get average of all readings (after 30s)"""
        if not self.all_bpm_readings or not self.all_spo2_readings:
            return None, None
        return (
            round(sum(self.all_bpm_readings) / len(self.all_bpm_readings), 1),
            round(sum(self.all_spo2_readings) / len(self.all_spo2_readings), 1)
        )
    
    def get_elapsed_time(self):
        """Get time elapsed since first reading"""
        if self.reading_start_time is None:
            return 0
        return time.time() - self.reading_start_time
    
    def is_reading_complete(self):
        """Check if 30 second reading period is complete"""
        return self.get_elapsed_time() >= READING_DURATION
    
    def reset(self):
        """Reset all buffers for new reading cycle"""
        self.bpm_buffer.clear()
        self.spo2_buffer.clear()
        self.all_bpm_readings.clear()
        self.all_spo2_readings.clear()
        self.reading_start_time = None

# -------------------------------
# Initialize Heart Rate Monitor
# -------------------------------
hr_monitor = heartrate_monitor.HeartRateMonitor(print_result=False)
hr_monitor.start_sensor()
time.sleep(2)

# -------------------------------
# Initialize CSV
# -------------------------------
try:
    with open(CSV_FILE, "x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "BPM", "SpO2", "Status", "ReadingCount"])
except FileExistsError:
    pass

# -------------------------------
# Send data to backend
# -------------------------------
def send_to_backend(data):
    try:
        response = requests.post(BACKEND_URL, json=data, timeout=5)
        if response.ok:
            print("✓ Data sent")
        else:
            print(f"✗ Backend error: {response.status_code}")
    except Exception as e:
        print(f"✗ Failed to send: {e}")

# -------------------------------
# Main loop
# -------------------------------
sensor_filter = SensorFilter(window_size=5)
last_update_time = time.time()
reading_complete = False

print("=" * 60)
print("HEALTH VITALS MONITOR - Real-time with 30s Accuracy")
print("=" * 60)
print("Place finger on sensor... readings will stabilize after 30s")
print("Press Ctrl+C to stop\n")
try:
    while True:

        # --- Get raw readings ---
        raw_bpm = hr_monitor.bpm
        raw_spo2 = getattr(hr_monitor, "spo2", None)  # FIX: None instead of 0

        # --- Add to filter if valid ---
        reading_ok = sensor_filter.add_reading(raw_bpm, raw_spo2)

        if reading_ok:
            current_time = time.time()
            elapsed = sensor_filter.get_elapsed_time()

            # --- Time to send update? ---
            if current_time - last_update_time >= UPDATE_INTERVAL:

                # === FINAL 30-sec AVERAGE ===
                if not reading_complete and sensor_filter.is_reading_complete():
                    bpm, spo2 = sensor_filter.get_final_average()
                    status = "STABLE"
                    reading_complete = True

                    print("\n==============================")
                    print("✓ 30-second accurate reading complete!")
                    print(f"Final BPM: {bpm} | SpO2: {spo2}%")
                    print(f"Valid readings: {len(sensor_filter.all_bpm_readings)}")
                    print("==============================\n")

                else:
                    # === REAL-TIME UPDATE ===
                    bpm, spo2 = sensor_filter.get_current_smoothed()
                    status = "READING"
                    remaining = max(0, READING_DURATION - elapsed)

                    progress = int((elapsed / READING_DURATION) * 20)
                    bar = "█" * progress + "░" * (20 - progress)

                    print(
                        f"[{bar}] {elapsed:.1f}s/30s | "
                        f"BPM: {bpm} | SpO2: {spo2}% | Status: {status}"
                    )

                # --- Send to backend ---
                if bpm is not None and spo2 is not None:
                    backend_data = {
                        "device_id": DEVICE_ID,
                        "current_bpm": bpm,
                        "current_spo2": spo2,
                        "status": status,
                        "elapsed_time": round(elapsed, 1),
                        "readings_count": len(sensor_filter.all_bpm_readings),
                        "timestamp": datetime.now().isoformat()
                    }
                    send_to_backend(backend_data)

                last_update_time = current_time

            # --- START NEW CYCLE ---
            if reading_complete:
                print("\nWaiting 5 seconds before new cycle...\n")
                time.sleep(5)

                print("🔄 Resetting buffers for new reading cycle...")
                sensor_filter.reset()
                reading_complete = False

                # IMPORTANT FIX: reset update timer
                last_update_time = time.time()

                print("▶ New reading cycle started!\n")

        # small delay
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\n\nStopping sensor...")
    hr_monitor.stop_sensor()
    print("Sensor stopped. Goodbye!")


try:
    while True:
        # Get raw readings from sensor
        raw_bpm = hr_monitor.bpm
        raw_spo2 = getattr(hr_monitor, "spo2", 0)
        
        # Add to filter if valid
        if sensor_filter.add_reading(raw_bpm, raw_spo2):
            current_time = time.time()
            elapsed = sensor_filter.get_elapsed_time()
            
            # Check if it's time to send an update
            if current_time - last_update_time >= UPDATE_INTERVAL:
                
                if not reading_complete and sensor_filter.is_reading_complete():
                    # Reading cycle complete - send FINAL accurate values
                    bpm, spo2 = sensor_filter.get_final_average()
                    status = "STABLE"
                    reading_complete = True
                    
                    print(f"\n{'=' * 60}")
                    print(f"✓ ACCURATE READING COMPLETE (30s average)")
                    print(f"  Final BPM: {bpm} | Final SpO2: {spo2}%")
                    print(f"  Based on {len(sensor_filter.all_bpm_readings)} valid readings")
                    print(f"{'=' * 60}\n")
                    
                else:
                    # Still collecting - send REAL-TIME smoothed values
                    bpm, spo2 = sensor_filter.get_current_smoothed()
                    status = "READING"
                    remaining = max(0, READING_DURATION - elapsed)
                    
                    # Progress indicator
                    progress = int((elapsed / READING_DURATION) * 20)
                    bar = "█" * progress + "░" * (20 - progress)
                    
                    print(f"[{bar}] {elapsed:.1f}s/{READING_DURATION}s | "
                          f"BPM: {bpm} | SpO2: {spo2}% | Status: {status}")
                
                if bpm is not None and spo2 is not None:
                    # Prepare backend data
                    backend_data = {
                        "device_id": DEVICE_ID,
                        "current_bpm": bpm,
                        "current_spo2": spo2,
                        "status": status,  # "READING" or "STABLE"
                        "elapsed_time": round(elapsed, 1),
                        "readings_count": len(sensor_filter.all_bpm_readings),
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    # Send to backend
                    send_to_backend(backend_data)
                    
                    # Log final reading to CSV
                    if status == "STABLE":
                        with open(CSV_FILE, "a", newline="") as f:
                            writer = csv.writer(f)
                            writer.writerow([
                                datetime.now(),
                                bpm,
                                spo2,
                                status,
                                len(sensor_filter.all_bpm_readings)
                            ])
                
                last_update_time = current_time
            
            # If reading is complete, wait a bit then start new cycle
            if reading_complete:
                print("\nWaiting 5 seconds before next reading cycle...\n")
                time.sleep(5)
                sensor_filter.reset()
                reading_complete = False
                print("Starting new reading cycle...")
        
        time.sleep(0.1)  # Small delay to prevent CPU overload

except KeyboardInterrupt:
    print("\n\nStopping sensor...")
    hr_monitor.stop_sensor()
    print("Sensor stopped. Goodbye!")

'''
"""
import time
import csv
import requests
from datetime import datetime
from collections import deque
from max30102 import heartrate_monitor

# -------------------------------
# CONFIGURATION
# -------------------------------
BACKEND_URL = "http://172.16.121.198:5000/api/vitals"
DEVICE_ID = "wearable_001"
CSV_FILE = "vitals_log.csv"
READING_DURATION = 30  # seconds for final accurate reading
SHORT_AVG_INTERVAL = 5  # seconds for sending smoothed 5-sec averages
BREAK_DURATION = 10     # seconds between cycles
UPDATE_INTERVAL = 0.5   # reading interval

# -------------------------------
# Sensor Filter Class
# -------------------------------
class SensorFilter:
    def __init__(self):
        self.bpm_buffer = deque()
        self.spo2_buffer = deque()
        self.all_bpm_readings = []
        self.all_spo2_readings = []
        self.reading_start_time = None
        self.last_short_avg_time = None

    def add_reading(self, bpm, spo2):
        if bpm is None or spo2 is None:
            return False
        if not (40 <= bpm <= 200) or not (70 <= spo2 <= 100):
            return False

        self.bpm_buffer.append(bpm)
        self.spo2_buffer.append(spo2)
        self.all_bpm_readings.append(bpm)
        self.all_spo2_readings.append(spo2)

        if self.reading_start_time is None:
            self.reading_start_time = time.time()
        if self.last_short_avg_time is None:
            self.last_short_avg_time = time.time()

        return True

    def get_short_average(self):
        if not self.bpm_buffer or not self.spo2_buffer:
            return None, None
        return round(sum(self.bpm_buffer)/len(self.bpm_buffer),1), round(sum(self.spo2_buffer)/len(self.spo2_buffer),1)

    def get_final_average(self):
        if not self.all_bpm_readings or not self.all_spo2_readings:
            return None, None
        return round(sum(self.all_bpm_readings)/len(self.all_bpm_readings),1), round(sum(self.all_spo2_readings)/len(self.all_spo2_readings),1)

    def reset(self):
        self.bpm_buffer.clear()
        self.spo2_buffer.clear()
        self.all_bpm_readings.clear()
        self.all_spo2_readings.clear()
        self.reading_start_time = None
        self.last_short_avg_time = None

    def elapsed_time(self):
        if self.reading_start_time is None:
            return 0
        return time.time() - self.reading_start_time

# -------------------------------
# Initialize sensor
# -------------------------------
hr_monitor = heartrate_monitor.HeartRateMonitor(print_result=False)
hr_monitor.start_sensor()
time.sleep(2)

# -------------------------------
# Initialize CSV
# -------------------------------
try:
    with open(CSV_FILE, "x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "BPM", "SpO2", "Status", "ReadingsCount"])
except FileExistsError:
    pass

# -------------------------------
# Send to backend
# -------------------------------
def send_to_backend(data):
    try:
        res = requests.post(BACKEND_URL, json=data, timeout=5)
        if res.ok:
            print("✓ Data sent")
        else:
            print(f"✗ Backend error: {res.status_code}")
    except Exception as e:
        print(f"✗ Failed to send: {e}")

# -------------------------------
# Main Loop
# -------------------------------
sensor_filter = SensorFilter()
try:
    while True:
        raw_bpm = hr_monitor.bpm
        raw_spo2 = getattr(hr_monitor, "spo2", 0)

        if sensor_filter.add_reading(raw_bpm, raw_spo2):
            now = time.time()
            # Send 5-second averages
            if now - sensor_filter.last_short_avg_time >= SHORT_AVG_INTERVAL:
                short_bpm, short_spo2 = sensor_filter.get_short_average()
                backend_data = {
                    "device_id": DEVICE_ID,
                    "current_bpm": short_bpm,
                    "current_spo2": short_spo2,
                    "status": "SHORT_AVG",
                    "elapsed_time": round(sensor_filter.elapsed_time(),1),
                    "readings_count": len(sensor_filter.all_bpm_readings),
                    "timestamp": datetime.now().isoformat()
                }
                send_to_backend(backend_data)
                sensor_filter.bpm_buffer.clear()
                sensor_filter.spo2_buffer.clear()
                sensor_filter.last_short_avg_time = now
                print(f"Short 5s avg -> BPM: {short_bpm}, SpO2: {short_spo2}%")

            # Check if final reading time reached
            if sensor_filter.elapsed_time() >= READING_DURATION:
                final_bpm, final_spo2 = sensor_filter.get_final_average()
                backend_data = {
                    "device_id": DEVICE_ID,
                    "current_bpm": final_bpm,
                    "current_spo2": final_spo2,
                    "status": "FINAL_AVG",
                    "elapsed_time": round(sensor_filter.elapsed_time(),1),
                    "readings_count": len(sensor_filter.all_bpm_readings),
                    "timestamp": datetime.now().isoformat()
                }
                send_to_backend(backend_data)

                # Log to CSV
                with open(CSV_FILE,"a",newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow([datetime.now(), final_bpm, final_spo2, "FINAL_AVG", len(sensor_filter.all_bpm_readings)])

                print(f"\n✓ FINAL 30s avg -> BPM: {final_bpm}, SpO2: {final_spo2}%")
                print(f"Waiting {BREAK_DURATION}s before next cycle...\n")
                sensor_filter.reset()
                time.sleep(BREAK_DURATION)

        time.sleep(UPDATE_INTERVAL)

except KeyboardInterrupt:
    print("\nStopping sensor...")
    hr_monitor.stop_sensor()
    print("Sensor stopped. Goodbye!")

"""

#!/usr/bin/env python3
import time
import csv
import requests
from datetime import datetime
from collections import deque
from max30102 import heartrate_monitor

# -------------------------------
# CONFIGURATION
# -------------------------------
BACKEND_URL = "http://172.16.121.198:5000/api/vitals"
DEVICE_ID = "wearable_001"
CSV_FILE = "vitals_log.csv"
READING_DURATION = 30     # final accurate reading duration (seconds)
SHORT_AVG_INTERVAL = 5    # seconds for short averages sent to backend
BREAK_DURATION = 10       # seconds break between cycles
POLL_INTERVAL = 0.1       # how often we poll the hr monitor (seconds)
SEND_TIMEOUT = 5          # requests timeout
MAX_SEND_RETRIES = 3      # retry attempts for posting to backend

# -------------------------------
# SENSOR FILTER
# -------------------------------
class SensorFilter:
    def __init__(self, short_window=5):
        self.short_window = short_window
        self.reset()

    def reset(self):
        self.short_bpm = deque(maxlen=self.short_window)
        self.short_spo2 = deque(maxlen=self.short_window)
        self.all_bpm = []
        self.all_spo2 = []
        self.start_ts = None
        self.last_short_sent = None

    def add(self, bpm, spo2):
        # Validate numeric
        try:
            bpm = float(bpm)
            spo2 = float(spo2)
        except Exception:
            return False

        # Range checks
        if not (30 <= bpm <= 220) or not (50 <= spo2 <= 100):
            return False

        self.short_bpm.append(bpm)
        self.short_spo2.append(spo2)
        self.all_bpm.append(bpm)
        self.all_spo2.append(spo2)

        if self.start_ts is None:
            self.start_ts = time.time()
            self.last_short_sent = self.start_ts

        return True

    def short_avg(self):
        if not self.short_bpm or not self.short_spo2:
            return None, None
        return round(sum(self.short_bpm)/len(self.short_bpm), 1), round(sum(self.short_spo2)/len(self.short_spo2), 1)

    def final_avg(self):
        if not self.all_bpm or not self.all_spo2:
            return None, None
        return round(sum(self.all_bpm)/len(self.all_bpm), 1), round(sum(self.all_spo2)/len(self.all_spo2), 1)

    def elapsed(self):
        return 0 if self.start_ts is None else time.time() - self.start_ts

# -------------------------------
# SEND WITH RETRIES
# -------------------------------
def send_to_backend(payload):
    for attempt in range(1, MAX_SEND_RETRIES+1):
        try:
            r = requests.post(BACKEND_URL, json=payload, timeout=SEND_TIMEOUT)
            if r.ok:
                print("✓ Data sent")
                return True
            else:
                print(f"✗ Backend error {r.status_code}: {r.text}")
        except Exception as e:
            print(f"✗ Failed to send (attempt {attempt}/{MAX_SEND_RETRIES}): {e}")
        time.sleep(0.5)
    return False

# -------------------------------
# CSV INIT
# -------------------------------
try:
    with open(CSV_FILE, "x", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "BPM", "SpO2", "Status", "ReadingCount"])
except FileExistsError:
    pass

# -------------------------------
# START SENSOR THREAD
# -------------------------------
try:
    hr_monitor = heartrate_monitor.HeartRateMonitor(print_result=False)
    # make thread a daemon to avoid join hang if main process killed
    hr_monitor.start_sensor()
    time.sleep(1.0)  # let thread warm up
except Exception as e:
    print("ERROR: Failed to start heart rate monitor thread:", e)
    raise SystemExit(1)

# -------------------------------
# MAIN LOOP
# -------------------------------
filterer = SensorFilter(short_window=int(SHORT_AVG_INTERVAL / max(POLL_INTERVAL, 0.05)))
last_display = 0
reading_complete = False

print("=== Health Vitals Monitor starting ===")
print("Place finger on sensor. Press Ctrl+C to stop.\n")

try:
    while True:
        # read latest from thread (thread-safe simple attributes)
        bpm = getattr(hr_monitor, "bpm", 0)
        spo2 = getattr(hr_monitor, "spo2", 0)

        # Try add reading (only valid readings counted)
        added = filterer.add(bpm, spo2)

        # progress display (every 0.5s)
        if time.time() - last_display >= 0.5:
            elapsed = filterer.elapsed()
            pct = min(1.0, elapsed / READING_DURATION) if READING_DURATION > 0 else 0
            blocks = int(pct * 20)
            bar = "█"*blocks + "░"*(20-blocks)
            print(f"[{bar}] {elapsed:5.1f}s/{READING_DURATION}s | RAW BPM:{bpm:.1f} RAW SpO2:{spo2:.1f}  ", end="\r", flush=True)
            last_display = time.time()

        # If we have a valid short average and short interval elapsed, send 5s avg
        if filterer.start_ts is not None and time.time() - filterer.last_short_sent >= SHORT_AVG_INTERVAL:
            short_bpm, short_spo2 = filterer.short_avg()
            if short_bpm is not None:
                payload = {
                    "device_id": DEVICE_ID,
                    "current_bpm": short_bpm,
                    "current_spo2": short_spo2,
                    "status": "SHORT_AVG",
                    "elapsed_time": round(filterer.elapsed(), 1),
                    "readings_count": len(filterer.all_bpm),
                    "timestamp": datetime.now().isoformat()
                }
                send_to_backend(payload)
            # clear short buffers to start next short interval
            filterer.short_bpm.clear()
            filterer.short_spo2.clear()
            filterer.last_short_sent = time.time()

        # If reading duration completed, compute final average, send + log, then break/wait/reset
        if filterer.start_ts is not None and filterer.elapsed() >= READING_DURATION:
            final_bpm, final_spo2 = filterer.final_avg()
            payload = {
                "device_id": DEVICE_ID,
                "current_bpm": final_bpm,
                "current_spo2": final_spo2,
                "status": "FINAL_AVG",
                "elapsed_time": round(filterer.elapsed(), 1),
                "readings_count": len(filterer.all_bpm),
                "timestamp": datetime.now().isoformat()
            }
            print("\n" + "="*60)
            print(f"FINAL 30s average -> BPM: {final_bpm}, SpO2: {final_spo2}% (based on {len(filterer.all_bpm)} valid readings)")
            print("="*60)
            send_to_backend(payload)

            # log final to CSV
            try:
                with open(CSV_FILE, "a", newline="") as f:
                    w = csv.writer(f)
                    w.writerow([datetime.now().isoformat(), final_bpm, final_spo2, "FINAL_AVG", len(filterer.all_bpm)])
            except Exception as e:
                print("✗ Failed to write CSV:", e)

            # wait the break then reset for next cycle
            print(f"Waiting {BREAK_DURATION}s before next cycle...\n")
            time.sleep(BREAK_DURATION)
            filterer.reset()
            last_display = 0
            continue

        time.sleep(POLL_INTERVAL)

except KeyboardInterrupt:
    print("\nCaught Ctrl+C — shutting down...")

finally:
    # proper shutdown of sensor thread
    try:
        hr_monitor.stop_sensor()
    except Exception as e:
        print("Warning: error stopping sensor thread:", e)
    print("Goodbye.")

