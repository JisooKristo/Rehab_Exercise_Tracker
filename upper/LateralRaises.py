# LateralRaises.py
import sys
import os

# Add parent directory to path to find utils folder
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'utils'))

# Import all required modules from centralized imports utility
from imports_utils import *

# Initialize MediaPipe Pose and Drawing utils
mp_pose = mp.solutions.pose

# Variables for angle thresholds
target_down_angle = 20  # Target angle when the arm is down
target_up_angle = 120  # Target angle when the arm is up
angle_tolerance = 10    # Tolerance around the target angles
incorrect_rep_min = 50  # Minimum angle for incorrect rep range
incorrect_rep_max = 100  # Maximum angle for incorrect rep range
over_extend_min = 130 # over extended for incorrect rep range
over_extend_max = 180 # over extended for incorrect rep range

# Get parameters from GUI
username = sys.argv[1]
selected_side = sys.argv[2].lower() if len(sys.argv) > 2 else "left"
target_reps = int(sys.argv[3]) if len(sys.argv) > 3 else 10
exercise_name = sys.argv[4] if len(sys.argv) > 4 else "Lateral Raises"

# Initialize the Excel logger
excel_logger = ExerciseExcelLogger(username, exercise_name)
wb = excel_logger.get_workbook()
rep_sheet = excel_logger.get_rep_sheet()
analog_sheet = excel_logger.get_analog_sheet()




# Function to log the start of a session with time and date
def log_start():
    excel_logger.log_session_start()

# Function to log the end of a session with time and date
def log_end():
    excel_logger.log_session_end()

# Function to log reps to Excel with an optional reason for incorrect reps
def log_rep(rep_number, side, rep_type, reason=""):
    excel_logger.log_rep(rep_number, side, rep_type, reason)

# Function to log analog data into the Excel sheet
def log_analog_data(frame_number, analog_data):
    excel_logger.log_analog_data(frame_number, analog_data)
    analog_data_list.append((frame_number, analog_data))  # Append for plotting

# Initialize serial communication with ESP32
try:
    # Try Windows COM ports first
    ports_to_try = ['COM3', 'COM4', 'COM5', '/dev/ttyUSB0', '/dev/ttyACM0']
    ser = None
    for port in ports_to_try:
        try:
            ser = serial.Serial(port, 115200, timeout=1)
            print(f"Connected to ESP32 on port {port}")
            break
        except (FileNotFoundError, serial.SerialException):
            continue
    
    if ser is None:
        print("Warning: Could not connect to ESP32 serial port. Using simulated data instead.")
except Exception as e:
    print(f"Warning: Serial port error. Using simulated data instead. Error: {e}")
    ser = None

# Function to read analog data from ESP32
# def read_analog_data():
#     if ser.in_waiting > 0:
#         try:
#             data = ser.readline().decode('utf-8').strip()
#             return float(data)  # Convert to float
#         except ValueError:
#             return None  # Handle invalid data
#     return None

def read_analog_data():
    return round(random.uniform(30, 1023), 2)  # Generate random float between 0 and 1023

# List to store analog readings for plotting
analog_data_list = []

# Function to create a scatter chart in Excel (from Code A)
def create_scatter_chart_in_excel(sheet, analog_data_list):
    chart = ScatterChart()
    chart.title = "Analog Value vs Frame"
    chart.x_axis.title = "Frame Number"
    chart.y_axis.title = "Analog Data"
    chart.style = 9

    # Set the X-axis and Y-axis data
    x_values = Reference(sheet, min_col=1, min_row=2, max_row=len(analog_data_list) + 1)  # Frame numbers
    y_values = Reference(sheet, min_col=2, min_row=2, max_row=len(analog_data_list) + 1)  # Analog values

    # Create a series and add to the chart
    series = Series(y_values, x_values)
    chart.series.append(series)

    # Disable the legend
    chart.legend = None

    # Add the chart to the sheet at a specific position
    sheet.add_chart(chart, "E5")


# Function to calculate the angle between three points
def calculate_angle(a, b, c):
    a, b, c = np.array(a), np.array(b), np.array(c)
    radians = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(a[1] - b[1], a[0] - b[0])
    angle = np.abs(radians * 180.0 / np.pi)
    return 360 - angle if angle > 180.0 else angle

# Function to close the application
def done_callback():
    global running
    running = False
    log_end()  # Log session end
    # After logging the analog data and once the session is complete, call this function
    create_scatter_chart_in_excel(analog_sheet, analog_data_list)

    # Save the workbook once at the end
    excel_logger.save()

    # Send email with the latest file
    send_exercise_data_email(excel_logger.get_folder_path(), exercise_name)
    root.quit()

root = tk.Tk()
root.title("Lateral Raises Detection")
root.geometry("1024x600")  # Set window size to 1024x600

# Create a frame for the video feed
video_frame = tk.Frame(root)
video_frame.pack()

# Create label to display the video feed
video_label = Label(video_frame)
video_label.pack()

# Create a left frame to contain the leg curl counters and incorrect counters
left_frame = tk.Frame(root)
left_frame.pack(side="left", padx=10, pady=10)



# Create labels for the curl counts
right_raise_label = Label(left_frame, text="Right Arm Raises: 0", font=("Helvetica", 12))
right_raise_label.pack(pady=5)

left_raise_label = Label(left_frame, text="Left Arm Raises: 0", font=("Helvetica", 12))
left_raise_label.pack(pady=5)


# Create labels for incorrect reps (placed below the curl counts)
right_incorrect_label = Label(left_frame, text="Right Incorrect Raises: 0", font=("Helvetica", 12))
right_incorrect_label.pack(pady=5)

left_incorrect_label = Label(left_frame, text="Left Incorrect Raises: 0", font=("Helvetica", 12))
left_incorrect_label.pack(pady=5)

# Add a label for total reps
total_reps_label = Label(root, text="Total Reps: 0", font=("Helvetica", 12))
total_reps_label.pack(pady=5)

done_button = tk.Button(root, text="Done", command=done_callback)
done_button.pack(side="bottom", pady=10)

# Start capturing video
# cap = cv2.VideoCapture("train model/lateral_raise.mp4")
cap = cv2.VideoCapture(0)

running = True

# Initialize MediaPipe Pose
pose = mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)

# Get side and target reps from command line arguments

selected_side = sys.argv[2] if len(sys.argv) > 1 else "left"
target_reps = int(sys.argv[3]) if len(sys.argv) > 2 else 10  # Default to 10 reps if not provided

right_raise_count = 0
left_raise_count = 0
right_incorrect_count = 0
left_incorrect_count = 0
# Initialize total reps count
total_reps = 0
total_rep_count = 0
right_arm_state = 'down'
left_arm_state = 'down'
right_arm_incorrect = False
left_arm_incorrect = False
frame_counter = 0  # Initialize frame counter


def check_completion():
    """Check if the exercise is complete and show a message."""
    if total_reps >= target_reps:
        messagebox.showinfo("Exercise Complete", "You have completed the lateral raises!")
        done_callback()
        
def update_curl_labels():
    if selected_side == "right":
        left_raise_label.pack_forget()
        right_raise_label.pack(pady=5)
        left_incorrect_label.pack_forget()
        right_incorrect_label.pack(pady=5)
    else:
        right_raise_label.pack_forget()
        left_raise_label.pack(pady=5)
        right_incorrect_label.pack_forget()
        left_incorrect_label.pack(pady=5)

update_curl_labels()


def show_frame():
    global right_raise_count, left_raise_count, right_incorrect_count, left_incorrect_count
    global right_arm_state, left_arm_state, right_arm_incorrect, left_arm_incorrect, frame_counter

    if not running:
        cap.release()
        cv2.destroyAllWindows()
        return

    ret, frame = cap.read()
    if not ret:
        return

    # Resize the frame to the desired resolution
    frame = cv2.resize(frame, (1024, 400))  # Resize frame to 1024x480

    frame_height, frame_width = frame.shape[:2]

    # Convert frame to RGB once
    image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = pose.process(image_rgb)

    if results.pose_landmarks:
        landmarks = results.pose_landmarks.landmark
        
        # Validate pose quality - only process if body is fully visible and confident
        pose_valid = PoseValidator.is_pose_valid(landmarks, exercise_name, selected_side, frame.shape)
        
        if not pose_valid:
            # Show warning that full body is not visible
            cv2.putText(frame, "Body not fully visible - adjust camera position", 
                       (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        else:
            # Log analog data for each frame, if valid
            analog_reading = read_analog_data()
            if analog_reading is not None:
                log_analog_data(frame_counter, analog_reading)  # Log data both to Excel and list
                frame_counter += 1

            # Direct access to landmarks without recalculating dimensions
            def get_landmark_coords(landmark_idx):
                return [landmarks[landmark_idx].x * frame_width, landmarks[landmark_idx].y * frame_height]

            right_shoulder, right_hip, right_wrist = get_landmark_coords(12), get_landmark_coords(24), get_landmark_coords(16)
            left_shoulder, left_hip, left_wrist = get_landmark_coords(11), get_landmark_coords(23), get_landmark_coords(15)

            right_arm_angle = calculate_angle(right_hip, right_shoulder, right_wrist)
            left_arm_angle = calculate_angle(left_hip, left_shoulder, left_wrist)

            right_rep_completed = False
            left_rep_completed = False
            right_arm_over_extend = False
            left_arm_over_extend = False
            # Updated process_side function to include reason logging
            def process_side(side, shoulder, hip, wrist, arm_angle, arm_state, arm_incorrect, incorrect_count, raise_count,
                             incorrect_label, raise_label, rep_completed, arm_over_extend, ):
                global total_reps, total_rep_count

                global over_extend_logged
                if 'over_extend_logged' not in globals():
                    over_extend_logged = False

                # Draw landmarks and calculate angles
                cv2.line(frame, tuple(map(int, shoulder)), tuple(map(int, hip)), (0, 255, 0), 2)
                cv2.line(frame, tuple(map(int, shoulder)), tuple(map(int, wrist)), (0, 255, 0), 2)
                cv2.putText(frame, f"Angle: {int(arm_angle)}", (int(shoulder[0]) + 10, int(shoulder[1]) - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)

                # Check if the arm is in the incorrect range during ascent
                if arm_state == 'down' and incorrect_rep_min <= arm_angle <= incorrect_rep_max:
                    arm_incorrect = True  # Flag the rep as incorrect
                    cv2.putText(frame, "Raise a bit more!", (int(shoulder[0]) + 10, int(shoulder[1]) + 20),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

                # Check if the arm reaches the target_up_angle during ascent
                if arm_state == 'down' and abs(arm_angle - target_up_angle) <= angle_tolerance:
                    # Only reset the incorrect flag during ascent if no over-extension occurred
                    if not arm_over_extend:
                        arm_incorrect = False
                    arm_state = 'up'  # Mark the arm as up

                    # Add visual feedback for correct "up" position
                    cv2.putText(frame, "Good! Now bring it down!", (int(shoulder[0]) + 10, int(shoulder[1]) + 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)  # Green text for positive feedback



                # Check for over-extension during ascent
                if arm_state == 'up' and over_extend_min <= arm_angle <= over_extend_max:
                    if not arm_over_extend:  # Only log over-extension once per rep
                        arm_over_extend = True  # Mark the arm as over-extended
                        arm_incorrect = True  # Ensure the rep is marked as incorrect

                        if not over_extend_logged:
                            log_rep(total_reps + 1, side, "incorrect", "over extend")  # Log the over-extension once
                            over_extend_logged = True  # Mark over-extension as logged for this rep c

                    cv2.putText(frame, "Over Extended!", (int(shoulder[0]) + 10, int(shoulder[1]) + 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)  # Visual feedback for over-extension

                # Check if the arm is in the down position during descent
                if abs(arm_angle - target_down_angle) <= angle_tolerance:
                    if arm_state == 'up' and not rep_completed:
                        total_rep_count += 1
                        # Ensure rep is marked incorrect if there was any over-extension or incorrect movement
                        if not arm_incorrect and not arm_over_extend:
                            raise_count += 1
                            raise_label.config(text=f"{side.capitalize()} Arm Raises: {raise_count}")
                            log_rep(total_rep_count, side, "correct")  # Log correct rep
                        else:
                            incorrect_count += 1
                            incorrect_label.config(text=f"{side.capitalize()} Incorrect Raises: {incorrect_count}")

                            # Add condition to log reason for incorrect rep
                            if arm_over_extend:
                                log_rep(total_rep_count, side, "incorrect", "Did not reach")

                        # Increment total reps count
                        total_reps += 1
                        total_reps_label.config(text=f"Total Reps: {total_reps}")
                        check_completion()  # Check if the target reps are completed

                        # Reset after counting
                        rep_completed = True
                        arm_state = 'down'
                        arm_over_extend = False  # Reset over-extension flag
                        arm_incorrect = False  # Reset incorrect flag
                        over_extend_logged = False

                    # If the arm is returning to the down position after an incorrect rep
                    elif arm_incorrect:
                        total_rep_count += 1
                        incorrect_count += 1
                        incorrect_label.config(text=f"{side.capitalize()} Incorrect Raises: {incorrect_count}")

                        # Add condition to log reason for incorrect rep
                        if arm_over_extend:

                            log_rep(total_rep_count, side, "incorrect", "over extend")  # Log with reason for incorrect rep
                        else:

                            log_rep(total_rep_count, side, "incorrect", "did not reach")  # Log with reason for incorrect rep

                        arm_incorrect = False  # Reset the incorrect flag
                        rep_completed = True  # Mark the rep as completed
                        arm_state = 'down'  # Reset arm state for the next rep cycle
                        arm_over_extend = False  # Reset over-extension flag
                        over_extend_logged = False

                        # Increment total reps count
                        total_reps += 1
                        total_reps_label.config(text=f"Total Reps: {total_reps}")
                        check_completion()  # Check if the target reps are completed

                return arm_state, arm_incorrect, incorrect_count, raise_count, rep_completed, arm_over_extend


               
            # Update the processing logic for right and left sides
            if selected_side == "right":
                right_arm_state, right_arm_incorrect, right_incorrect_count, right_raise_count, right_rep_completed, right_arm_over_extend = process_side(
                    "Right", right_shoulder, right_hip, right_wrist, right_arm_angle, right_arm_state, right_arm_incorrect,
                    right_incorrect_count, right_raise_count, right_incorrect_label, right_raise_label, right_rep_completed,
                    right_arm_over_extend)
            else:
                left_arm_state, left_arm_incorrect, left_incorrect_count, left_raise_count, left_rep_completed, left_arm_over_extend = process_side(
                    "Left", left_shoulder, left_hip, left_wrist, left_arm_angle, left_arm_state, left_arm_incorrect,
                    left_incorrect_count, left_raise_count, left_incorrect_label, left_raise_label, left_rep_completed,
                    left_arm_over_extend)

    img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    imgtk = ImageTk.PhotoImage(image=img)

    video_label.imgtk = imgtk
    video_label.configure(image=imgtk)

    video_label.after(10, show_frame)

# Log session start
log_start()

# Start showing the video feed
show_frame()

root.mainloop()