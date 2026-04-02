# BicepCurls.py
import sys
import os

# Add parent directory to path to find utils folder
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'utils'))

# Import all required modules from centralized imports utility
from imports_utils import *

# Initialize MediaPipe Pose and Drawing utils
mp_drawing = mp.solutions.drawing_utils
mp_pose = mp.solutions.pose

# Get parameters from GUI
username = sys.argv[1]
selected_side = sys.argv[2].lower()
target_reps = int(sys.argv[3])
exercise_name = sys.argv[4]

# Initialize the Excel logger
excel_logger = ExerciseExcelLogger(username, exercise_name)
wb = excel_logger.get_workbook()
rep_sheet = excel_logger.get_rep_sheet()
analog_sheet = excel_logger.get_analog_sheet()
excel_file = excel_logger.get_excel_file_path()

# Variables for angle thresholds
target_up_angle = 50  # Arm bent, e.g., when the user is at the top of the curl
target_down_angle = 130  # Arm extended, e.g., when the user is at the bottom of the curl
angle_tolerance = 10  # Tolerance to account for small variations in user movement
incorrect_rep_min = 70  # Minimum angle for incorrect rep range
incorrect_rep_max = 110  # Maximum angle for incorrect rep range

# Function to log the start of a session with time and date
def log_start():
    excel_logger.log_session_start()

# Function to log the end of a session with time and date
def log_end():
    excel_logger.log_session_end()

# Function to log reps to Excel (now with a reason argument)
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
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)
    ba = a - b
    bc = c - b
    cos_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc))
    angle = np.degrees(np.arccos(cos_angle))
    return angle if angle < 180 else 360 - angle

# Function to close the application and log end




# Modified done_callback to save the file only once at the end of the session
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

# Initialize Tkinter window
root = tk.Tk()
root.title("Bicep Curl Counter")
root.geometry("1024x600")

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
right_curl_label = Label(left_frame, text="Right Arm Curls: 0", font=("Helvetica", 12))
right_curl_label.pack(pady=5)

left_curl_label = Label(left_frame, text="Left Arm Curls: 0", font=("Helvetica", 12))
left_curl_label.pack(pady=5)


# Create labels for incorrect reps (placed below the curl counts)
right_incorrect_label = Label(left_frame, text="Right Incorrect Curls: 0", font=("Helvetica", 12))
right_incorrect_label.pack(pady=5)

left_incorrect_label = Label(left_frame, text="Left Incorrect Curls: 0", font=("Helvetica", 12))
left_incorrect_label.pack(pady=5)


# Create "Done" button at the bottom of the window
done_button = tk.Button(root, text="Done", command=done_callback)
done_button.pack(side="bottom", pady=5)


progress_down_label = Label(root, text="Down Progress")
progress_down_label.pack()


progress_down_bar = Progressbar(root, orient="horizontal", length=300, mode="determinate", maximum=100)
progress_down_bar.pack(pady=5)

down_percent_label = Label(root, text="0%")  # Label for down progress percentage
down_percent_label.pack(pady=2)

# Initialize a label for feedback on incorrect range of motion
feedback_label = Label(root, text="", font=("Helvetica", 12), fg="red")
feedback_label.pack(side="right", pady=5)  # Move the feedback label to the right side


# Start capturing video from the webcam
# cap = cv2.VideoCapture("train model/Bicep_Curl.mp4")
cap = cv2.VideoCapture(0)
running = True

# Initialize the MediaPipe Pose object globally
pose = mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)

# Determine if left or right side was selected and fetch repetitions from the argument
selected_side = sys.argv[2] if len(sys.argv) > 1 else "left"  # Default to left if not provided
reps = int(sys.argv[3]) if len(sys.argv) > 2 else 10  # Default to 10 reps if not provided

# Initialize variables for counting curls
right_curl_count = 0
left_curl_count = 0
right_incorrect_count = 0
left_incorrect_count = 0
right_arm_state = None
left_arm_state = None
right_arm_incorrect = False
left_arm_incorrect = False
frame_counter = 0  # Initialize frame counter

# Initialize Rep_Total
Rep_Total = 0

# Show relevant curl label based on selected side
def update_curl_labels():
    if selected_side == "right":
        left_curl_label.pack_forget()  # Hide left curl count
        right_curl_label.pack(pady=5)  # Show right curl count
        left_incorrect_label.pack_forget()  # Hide left incorrect count
        right_incorrect_label.pack(pady=5)  # Show right incorrect count
    else:
        right_curl_label.pack_forget()  # Hide right curl count
        left_curl_label.pack(pady=5)  # Show left curl count
        right_incorrect_label.pack_forget()  # Hide right incorrect count
        left_incorrect_label.pack(pady=5)  # Show left incorrect count

# Initialize the selected side
update_curl_labels()

def check_completion():
    global Rep_Total
    Rep_Total = right_curl_count + left_curl_count + right_incorrect_count + left_incorrect_count
    if Rep_Total >= reps:
        messagebox.showinfo("Exercise Complete", f"Congratulations! You have completed {Rep_Total} reps.")
        done_callback()  # End the application

def display_feedback(frame, text, position, color=(0, 255, 0)):
    cv2.putText(frame, text, position, cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2, cv2.LINE_AA)

def show_frame():
    global right_curl_count, left_curl_count, right_incorrect_count, left_incorrect_count
    global right_arm_state, left_arm_state, right_arm_incorrect, left_arm_incorrect, frame_counter

    if not running:
        cap.release()
        cv2.destroyAllWindows()
        return

    ret, frame = cap.read()
    if not ret:
        return

    # Resize the frame to reduce computational load
    frame = cv2.resize(frame, (1024, 400))  # Adjust resolution based on your performance needs

    # Convert the BGR frame to RGB for processing
    image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image.flags.writeable = False

    # Detect the pose and landmarks (optimize MediaPipe config)
    results = pose.process(image)

    # Convert back to BGR for OpenCV
    image.flags.writeable = True
    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

    # If pose landmarks are detected, process them
    if results.pose_landmarks:
        landmarks = results.pose_landmarks.landmark
        
        # Validate pose quality - only process if body is fully visible and confident
        pose_valid = PoseValidator.is_pose_valid(landmarks, exercise_name, selected_side, frame.shape)
        
        if not pose_valid:
            # Show warning that full body is not visible
            cv2.putText(image, "Body not fully visible - adjust camera position", 
                       (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        else:
            # Only process if pose is valid
            # Log analog data for each frame, if valid
            analog_reading = read_analog_data()
            if analog_reading is not None:
                log_analog_data(frame_counter, analog_reading)  # Log data both to Excel and list
                frame_counter += 1

            # Process landmarks for the selected side
            if selected_side == "right":
                right_shoulder = [landmarks[12].x * frame.shape[1], landmarks[12].y * frame.shape[0]]
                right_elbow = [landmarks[14].x * frame.shape[1], landmarks[14].y * frame.shape[0]]
                right_wrist = [landmarks[16].x * frame.shape[1], landmarks[16].y * frame.shape[0]]

                # Calculate the right elbow angle
                right_elbow_angle = calculate_angle(right_shoulder, right_elbow, right_wrist)

                down_progress = min(100, max(0, (
                        (right_elbow_angle - target_up_angle) / (target_down_angle - target_up_angle)) * 100))
                progress_down_bar['value'] = down_progress
                down_percent_label.config(text=f"{int(down_progress)}%")

                # Draw the right arm landmarks and display the angle
                cv2.putText(image, str(int(right_elbow_angle)),
                            (int(right_elbow[0]), int(right_elbow[1])),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4)  # Black outline
                cv2.putText(image, str(int(right_elbow_angle)),
                            (int(right_elbow[0]), int(right_elbow[1])),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)  # Green text
                cv2.circle(image, tuple(np.int32(right_shoulder)), 5, (0, 255, 0), -1)  # Green circle for right shoulder
                cv2.circle(image, tuple(np.int32(right_elbow)), 5, (0, 255, 0), -1)  # Green circle for right elbow
                cv2.circle(image, tuple(np.int32(right_wrist)), 5, (0, 255, 0), -1)  # Green circle for right wrist
                cv2.line(image, tuple(np.int32(right_shoulder)), tuple(np.int32(right_elbow)), (0, 255, 0), 2)
                cv2.line(image, tuple(np.int32(right_elbow)), tuple(np.int32(right_wrist)), (0, 255, 0), 2)

                # Logic to count right arm curls and incorrect reps
                if abs(right_elbow_angle - target_up_angle) <= angle_tolerance:
                    right_arm_state = 'up'
                    right_arm_incorrect = False  # Reset incorrect flag when arm is in correct up position

                    # Visual feedback for correct curl position
                    cv2.putText(image, "Good job!", (int(frame.shape[1] // 2 - 100), 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 4)  # Green "Good job!" message

                if right_arm_incorrect:
                    cv2.putText(image, "Raise a bit more!", (50, 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                else:
                    cv2.putText(image, "", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

                # Check if the arm angle drops below the target_up_angle during a rep
                if right_elbow_angle < target_up_angle:
                    right_arm_incorrect = True  # Flag the rep as incorrect

                if right_arm_state == 'down' and incorrect_rep_min <= right_elbow_angle <= incorrect_rep_max:
                    right_arm_incorrect = True  # Flag the rep as incorrect

                if abs(right_elbow_angle - target_down_angle) <= angle_tolerance:

                    if right_arm_state == 'up' and not right_arm_incorrect:
                        right_curl_count += 1
                        right_curl_label.config(text=f"Right Arm Curls: {right_curl_count}")
                        Rep_Total = right_curl_count + left_curl_count + right_incorrect_count + left_incorrect_count
                        log_rep(Rep_Total, "right", "correct")
                    elif right_arm_incorrect:
                        right_incorrect_count += 1
                        right_incorrect_label.config(text=f"Right Incorrect Curls: {right_incorrect_count}")
                        Rep_Total = right_curl_count + left_curl_count + right_incorrect_count + left_incorrect_count
                        log_rep(Rep_Total, "right", "incorrect","Did not reach")
                        right_arm_incorrect = False  # Reset incorrect flag
                    right_arm_state = 'down'  # Reset arm state for the next rep cycle

            elif selected_side == "left":
                left_shoulder = [landmarks[11].x * frame.shape[1], landmarks[11].y * frame.shape[0]]
                left_elbow = [landmarks[13].x * frame.shape[1], landmarks[13].y * frame.shape[0]]
                left_wrist = [landmarks[15].x * frame.shape[1], landmarks[15].y * frame.shape[0]]

                # Calculate the left elbow angle
                left_elbow_angle = calculate_angle(left_shoulder, left_elbow, left_wrist)

                down_progress = min(100, max(0, (
                        (left_elbow_angle - target_up_angle) / (target_down_angle - target_up_angle)) * 100))
                progress_down_bar['value'] = down_progress
                down_percent_label.config(text=f"{int(down_progress)}%")

                # Draw the left arm landmarks and display the angle
                cv2.putText(image, str(int(left_elbow_angle)),
                            (int(left_elbow[0]), int(left_elbow[1])),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4)  # Black outline
                cv2.putText(image, str(int(left_elbow_angle)),
                            (int(left_elbow[0]), int(left_elbow[1])),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)  # Green text
                cv2.circle(image, tuple(np.int32(left_shoulder)), 5, (0, 255, 0), -1)  # Green circle for left shoulder
                cv2.circle(image, tuple(np.int32(left_elbow)), 5, (0, 255, 0), -1)  # Green circle for left elbow
                cv2.circle(image, tuple(np.int32(left_wrist)), 5, (0, 255, 0), -1)  # Green circle for left wrist
                cv2.line(image, tuple(np.int32(left_shoulder)), tuple(np.int32(left_elbow)), (0, 255, 0), 2)
                cv2.line(image, tuple(np.int32(left_elbow)), tuple(np.int32(left_wrist)), (0, 255, 0), 2)

                # Logic to count left arm curls and incorrect reps
                if abs(left_elbow_angle - target_up_angle) <= angle_tolerance:
                    left_arm_state = 'up'
                    left_arm_incorrect = False  # Reset incorrect flag when arm is in correct up position

                    # Visual feedback for correct curl position
                    cv2.putText(image, "Good job!", (int(frame.shape[1] // 2 - 100), 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 4)  # Green "Good job!" message

                if left_arm_incorrect:
                    cv2.putText(image, "Raise a bit more!", (50, 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                else:
                    cv2.putText(image, "", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

                # Check if the arm angle drops below the target_up_angle during a rep
                if left_elbow_angle < target_up_angle:
                    left_arm_incorrect = True  # Flag the rep as incorrect

                if left_arm_state == 'down' and incorrect_rep_min <= left_elbow_angle <= incorrect_rep_max:
                    left_arm_incorrect = True  # Flag the rep as incorrect

                if abs(left_elbow_angle - target_down_angle) <= angle_tolerance:

                    if left_arm_state == 'up' and not left_arm_incorrect:
                        left_curl_count += 1
                        left_curl_label.config(text=f"Left Arm Curls: {left_curl_count}")
                        Rep_Total = right_curl_count + left_curl_count + right_incorrect_count + left_incorrect_count
                        log_rep(Rep_Total, "left", "correct")
                    elif left_arm_incorrect:
                        left_incorrect_count += 1
                        left_incorrect_label.config(text=f"Left Incorrect Curls: {left_incorrect_count}")
                        Rep_Total = right_curl_count + left_curl_count + right_incorrect_count + left_incorrect_count
                        log_rep(Rep_Total, "left", "incorrect", "Did not reach")
                        left_arm_incorrect = False  # Reset incorrect flag
                    left_arm_state = 'down'  # Reset arm state for the next rep cycle

            # Check if the goal number of reps is reached
            check_completion()

    # Convert BGR to RGB for display in Tkinter
    display_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    display_image = Image.fromarray(display_image)
    image_tk = ImageTk.PhotoImage(display_image)
    video_label.config(image=image_tk)
    video_label.image = image_tk

    # Continue displaying the frames
    root.after(10, show_frame)


# Log session start
log_start()

# Start showing the video feed
show_frame()

# Start the Tkinter main loop
root.mainloop()