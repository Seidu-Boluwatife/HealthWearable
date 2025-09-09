"""import time
from datetime import datetime
from max30102.max30102 import MAX30102
from max30102 import heartrate_monitor
import csv


# Initialize sensor
m = MAX30102()
 "hr_monitor = heartrate_monitor.HeartRateMonitor()"
hr_monitor = heartrate_monitor.heartrate_monitor(print_result =True)
hr_monitor.start_sensor()
time.sleep(2)

# Last values (for BP estimation)
last_values = {
    "systolic": 120,
    "diastolic": 80,
    "heart_rate": 72,
    "spo2": 98
}

# Function to simulate motion state
def get_motion_state():
    import random
    states = ["Resting", "Walking", "Active"]
    weights = [0.5, 0.35, 0.15]
    return random.choices(states, weights)[0]

# Function to read sensor
def read_sensor(last_values):
    try:
        red, ir = m.read_sequential()
        heart_rate, spo2 = hr_monitor.calc_hr_and_spo2(ir, red)

        if len(red) > 50:
            pulse_amp = sum(red[-50:]) / 50
        els
            pulse_amp = sum(red) / len(red)

        # Estimate BP trend
        systolic = last_values['systolic'] * 0.7 + (110 + pulse_amp / 10000) * 0.3
        diastolic = last_values['diastolic'] * 0.7 + (70 + pulse_amp / 12000) * 0.3

        # Clamp values
        systolic = max(90, min(180, systolic))
        diastolic = max(60, min(120, diastolic))
        heart_rate = max(50, min(150, heart_rate))
        spo2 = max(88, min(100, spo2))

        return {
            "systolic": int(systolic),
            "diastolic": int(diastolic),
            "heart_rate": int(heart_rate),
            "spo2": round(spo2, 1)
        }
    except Exception as e:
        print("Sensor read error:", e)
        return last_values




# Initialize CSV file (add header if it doesn't exist)
csv_file = "vitals_log.csv"
try:
    with open(csv_file, "x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "systolic", "diastolic", "heart_rate", "spo2", "motion_state"])
except FileExistsError:
    pass  # file already exists

# Main loop
print("Starting Health Vitals Monitor (Ctrl+C to stop)...\n")
while True:
    vitals = read_sensor(last_values)
    last_values = vitals
    motion = get_motion_state()

    # Display in terminal
    print(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
          f"BP: {vitals['systolic']}/{vitals['diastolic']} mmHg | "
          f"HR: {vitals['heart_rate']} bpm | "
          f"SpO₂: {vitals['spo2']}% | "
          f"Motion: {motion}")

    # Log to CSV
    with open(csv_file, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([datetime.now(), vitals['systolic'], vitals['diastolic'],
                         vitals['heart_rate'], vitals['spo2'], motion])

    time.sleep(2)  # update every 2 seconds

"""

'''

import time
from datetime import datetime
from max30102 import heartrate_monitor
import csv
import random

# Initialize sensor thread
hr_monitor = heartrate_monitor.HeartRateMonitor(print_result=True)
hr_monitor.start_sensor()
time.sleep(2)  # allow the thread to gather initial data

# Last values (for BP estimation)
last_values = {
    "systolic": 120,
    "diastolic": 80,
    "heart_rate": 72,
    "spo2": 98
}

# Function to simulate motion state
def get_motion_state():
    states = ["Resting", "Walking", "Active"]
    weights = [0.5, 0.35, 0.15]
    return random.choices(states, weights)[0]

# Function to read sensor
def read_sensor(last_values):
    try:
        heart_rate = hr_monitor.bpm             # get current BPM from thread
        spo2 = getattr(hr_monitor, 'spo2', 98)  # if you added spo2 in HeartRateMonitor

        # Use pulse amplitude approximation for BP (optional, can improve later)
        pulse_amp = 1000  # dummy value or read from sensor if available

        # Estimate BP trend
        systolic = last_values['systolic'] * 0.7 + (110 + pulse_amp / 10000) * 0.3
        diastolic = last_values['diastolic'] * 0.7 + (70 + pulse_amp / 12000) * 0.3

        # Clamp values
        systolic = max(90, min(180, systolic))
        diastolic = max(60, min(120, diastolic))
        heart_rate = max(50, min(150, heart_rate))
        spo2 = max(88, min(100, spo2))

        return {
            "systolic": int(systolic),
            "diastolic": int(diastolic),
            "heart_rate": int(heart_rate),
            "spo2": round(spo2, 1)
        }
    except Exception as e:
        print("Sensor read error:", e)
        return last_values

# Initialize CSV file (add header if it doesn't exist)
csv_file = "vitals_log.csv"
try:
    with open(csv_file, "x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "systolic", "diastolic", "heart_rate", "spo2", "motion_state"])
except FileExistsError:
    pass  # file already exists

# Main loop
print("Starting Health Vitals Monitor (Ctrl+C to stop)...\n")
try:
    while True:
        vitals = read_sensor(last_values)
        last_values = vitals
        motion = get_motion_state()

        # Display in terminal
        print(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
              f"BP: {vitals['systolic']}/{vitals['diastolic']} mmHg | "
              f"HR: {vitals['heart_rate']} bpm | "
              f"SpO₂: {vitals['spo2']}% | "
              f"Motion: {motion}")

        # Log to CSV
        with open(csv_file, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([datetime.now(), vitals['systolic'], vitals['diastolic'],
                             vitals['heart_rate'], vitals['spo2'], motion])

        time.sleep(2)  # update every 2 seconds

except KeyboardInterrupt:
    print("\nStopping sensor...")
    hr_monitor.stop_sensor()

'''


from max30102 import heartrate_monitor
import time
from datetime import datetime
import csv
import random

# Initialize HeartRateMonitor
hr_monitor = heartrate_monitor.HeartRateMonitor(print_result=True)
hr_monitor.start_sensor()

# Last values (for BP estimation if you want to add it)
last_values = {
    "systolic": 120,
    "diastolic": 80,
}

# CSV setup
csv_file = "vitals_log.csv"
try:
    with open(csv_file, "x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "BPM", "SpO2", "Motion"])
except FileExistsError:
    pass  # file already exists

# Function to simulate motion state
def get_motion_state():
    states = ["Resting", "Walking", "Active"]
    weights = [0.5, 0.35, 0.15]
    return random.choices(states, weights)[0]

# Main loop
print("Starting Health Vitals Monitor (Ctrl+C to stop)...\n")
try:
    while True:
        bpm = hr_monitor.bpm
        spo2 = getattr(hr_monitor, "spo2", 0)  # in case spo2 is not yet set
        motion = get_motion_state()

        # Display in terminal
        print(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
              f"BPM: {bpm:.1f} | SpO2: {spo2:.1f}% | Motion: {motion}")

        # Log to CSV
        with open(csv_file, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([datetime.now(), bpm, spo2, motion])

        time.sleep(2)  # update every 2 seconds

except KeyboardInterrupt:
    print("Stopping sensor...")
    hr_monitor.stop_sensor()
    print("Sensor stopped.")

