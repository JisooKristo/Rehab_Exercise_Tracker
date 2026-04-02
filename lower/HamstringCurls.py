# HamstringCurls.py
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

# Set the target angles for hamstring curls
target_up_angle = 90  # Target angle when the leg is up
target_down_angle = 160  # Target angle when the leg is down
angle_tolerance = 10  # Allowable deviation from the target angles (in degrees)

# Define incorrect rep range
incorrect_rep_min = 100  # Minimum angle for incorrect rep range
incorrect_rep_max = 150  # Maximum angle for incorrect rep range


# Function to log the start of a session with time and date
def log_start():
    excel_logger.log_session_start()

# Function to log the end of a session with time and date
def log_end():
    excel_logger.log_session_end()

# Function to log reps to Excel (now with a reason argument)
def log_rep(rep_number, side, rep_type, reason=""):
    excel_logger.log_rep(rep_number, side, rep_type, reason)

# Function to log continuous analog data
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
    vector_1, vector_2 = a - b, c - b
    angle = np.arctan2(vector_2[1], vector_2[0]) - np.arctan2(vector_1[1], vector_1[0])
    angle = np.degrees(angle) % 360
    return angle if angle <= 180 else 360 - angle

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

# Function to pause/resume video when spacebar is pressed
def toggle_pause(event):
    global paused
    paused = not paused  # Toggle paused state

# Initialize variables for counting hamstring curls
curl_counts = {'right': 0, 'left': 0}
incorrect_counts = {'right': 0, 'left': 0}  # Incorrect rep counts
leg_states = {'right': None, 'left': None}
leg_incorrect = {'right': False, 'left': False}  # Flags for incorrect reps
total_reps = 0

paused = False  # Variable to track whether the video is paused

root = tk.Tk()
root.title("Hamstring Curl Detection")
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
right_leg_label = Label(left_frame, text="Right Leg Curls: 0", font=("Helvetica", 12))
right_leg_label.pack(pady=5)

left_leg_label = Label(left_frame, text="Left Leg Curls: 0", font=("Helvetica", 12))
left_leg_label.pack(pady=5)

# Create labels for incorrect reps (placed below the curl counts)
right_incorrect_label = Label(left_frame, text="Right Incorrect Curls: 0", font=("Helvetica", 12))
right_incorrect_label.pack(pady=5)

left_incorrect_label = Label(left_frame, text="Left Incorrect Curls: 0", font=("Helvetica", 12))
left_incorrect_label.pack(pady=5)

# Add progress bars and percent labels for the up and down angles
progress_up_label = Label(root, text="Up Progress")
progress_up_label.pack()

progress_up_bar = Progressbar(root, orient="horizontal", length=300, mode="determinate", maximum=100)
progress_up_bar.pack(pady=5)

up_percent_label = Label(root, text="0%")  # Label for up progress percentage
up_percent_label.pack(pady=2)

# Create "Done" button at the bottom of the window
done_button = tk.Button(root, text="Done", command=done_callback)
done_button.pack(side="bottom", pady=5)
# Bind spacebar to toggle pause/resume
root.bind("<space>", toggle_pause)
# Start capturing video from the webcam
# cap = cv2.VideoCapture("video/hamstring.mp4")
cap = cv2.VideoCapture(0) # Use webcam

# Set lower resolution to optimize performance
running = True

# Initialize MediaPipe Pose object
pose = mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)

# Get side argument from command line

selected_side = sys.argv[2] if len(sys.argv) > 1 else "right"
# Get the reps target from the GUI
target_reps = int(sys.argv[3])  # Get the target reps from command-line argument
# Show only the label for the selected side
if selected_side == "right":
    left_leg_label.pack_forget()  # Hide left leg label
    left_incorrect_label.pack_forget()  # Hide left incorrect label
elif selected_side == "left":
    right_leg_label.pack_forget()  # Hide right leg label
    right_incorrect_label.pack_forget()  # Hide right incorrect label

# Initialize Rep_Total
Rep_Total = 0
frame_counter = 0  # Initialize frame counter

# Function to check if the total reps (correct + incorrect) have been reached
def check_completion():
    global Rep_Total
    Rep_Total = curl_counts['right'] + curl_counts['left'] + incorrect_counts['right'] + incorrect_counts['left']
    if Rep_Total >= target_reps:
        messagebox.showinfo("Exercise Complete", f"Congratulations! You have completed {Rep_Total} reps.")
        done_callback()  # End the application

# Function to process the video frame
def show_frame():
    global curl_counts, incorrect_counts, leg_states, leg_incorrect, target_reps
    global total_reps, frame_counter
    if not running:
        cap.release()
        cv2.destroyAllWindows()
        return

    if not paused:  # Only process frames if not paused
        ret, frame = cap.read()
        if not ret:
            return

        # Resize the frame to the desired resolution
        frame = cv2.resize(frame, (1024, 400))  # Resize frame to 1024x480

        # Convert the BGR frame to RGB for processing
        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False

        # Detect the pose and landmarks
        results = pose.process(image)

        # Convert back to BGR for OpenCV
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        if results.pose_landmarks:
            landmarks = results.pose_landmarks.landmark
            
            # Validate pose quality - only process if body is fully visible and confident
            pose_valid = PoseValidator.is_pose_valid(landmarks, exercise_name, selected_side, frame.shape)
            
            if not pose_valid:
                # Show warning that full body is not visible
                cv2.putText(image, "Body not fully visible - adjust camera position", 
                           (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            else:
                # Read and log analog data only if pose is valid
                analog_reading = read_analog_data()
                if analog_reading is not None:
                    analog_data_list.append(analog_reading)  # Append data to list
                    # Log analog data continuously for each frame
                    log_analog_data(frame_counter, analog_reading)
                    frame_counter += 1

                # Get coordinates for selected leg side (hip, knee, ankle)
                leg_index = 24 if selected_side == 'right' else 23
                hip = [landmarks[leg_index].x * frame.shape[1], landmarks[leg_index].y * frame.shape[0]]
                knee = [landmarks[leg_index + 2].x * frame.shape[1], landmarks[leg_index + 2].y * frame.shape[0]]
                ankle = [landmarks[leg_index + 4].x * frame.shape[1], landmarks[leg_index + 4].y * frame.shape[0]]

                # Calculate the hamstring curl angle for selected leg (hip, knee, ankle)
                leg_angle = calculate_angle(hip, knee, ankle)

                # Update the curl count and incorrect rep count based on leg position
                if target_up_angle - angle_tolerance <= leg_angle <= target_up_angle + angle_tolerance:  # Leg up
                    leg_states[selected_side] = 'up'
                    leg_incorrect[selected_side] = False  # Reset incorrect flag when leg is in correct up position

                    # Visual feedback for correct curl position
                    cv2.putText(image, "Good job!", (int(frame.shape[1] // 2 - 100), 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 255, 0), 4)  # Green "Good job!" message

                if leg_states[selected_side] == 'down' and incorrect_rep_min <= leg_angle <= incorrect_rep_max:
                    leg_incorrect[selected_side] = True  # Flag the rep as incorrect

                    cv2.putText(image, "Raise a bit more!", (50, 50),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

                if target_down_angle - angle_tolerance <= leg_angle <= target_down_angle + angle_tolerance:  # Leg down
                    if leg_states[selected_side] == 'up' and not leg_incorrect[selected_side]:
                        total_reps += 1
                        curl_counts[selected_side] += 1
                        right_leg_label.config(text=f"Right Leg Curls: {curl_counts['right']}")
                        left_leg_label.config(text=f"Left Leg Curls: {curl_counts['left']}")
                        log_rep(total_reps, selected_side, "correct")
                    elif leg_incorrect[selected_side]:
                        total_reps += 1
                        incorrect_counts[selected_side] += 1
                        right_incorrect_label.config(text=f"Right Incorrect Curls: {incorrect_counts['right']}")
                        left_incorrect_label.config(text=f"Left Incorrect Curls: {incorrect_counts['left']}")
                        log_rep(total_reps, selected_side, "incorrect", "Did not Reach" )
                        leg_incorrect[selected_side] = False  # Reset incorrect flag
                    leg_states[selected_side] = 'down'  # Reset leg state for the next rep cycle

                # Update progress bars
                down_progress = min(100, max(0, ((leg_angle - target_up_angle) / (target_down_angle - target_up_angle)) * 100))
                up_progress = 100 - down_progress
                progress_up_bar['value'] = up_progress
                up_percent_label.config(text=f"{int(up_progress)}%")

                # Display the angle and landmarks
                cv2.putText(image, f"Angle: {int(leg_angle)}",
                            (int(knee[0]) + 10, int(knee[1]) - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)

                cv2.circle(image, tuple(np.int32(hip)), 5, (0, 255, 0), -1)
                cv2.circle(image, tuple(np.int32(knee)), 5, (0, 255, 0), -1)
                cv2.circle(image, tuple(np.int32(ankle)), 5, (0, 255, 0), -1)

                cv2.line(image, tuple(np.int32(hip)), tuple(np.int32(knee)), (0, 255, 0), 2)
                cv2.line(image, tuple(np.int32(knee)), tuple(np.int32(ankle)), (0, 255, 0), 2)

        # Update the video feed label with the current frame
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(image_rgb)
        imgtk = ImageTk.PhotoImage(image=img)
        video_label.imgtk = imgtk
        video_label.configure(image=imgtk)

        # Check if the total reps (correct + incorrect) have been reached
        check_completion()

    # Call this function again after a small delay (to prevent excessive CPU usage)
    video_label.after(1, show_frame)

# Log session start
log_start()

# Start showing video frames
show_frame()

# Start the Tkinter main loop
root.mainloop()