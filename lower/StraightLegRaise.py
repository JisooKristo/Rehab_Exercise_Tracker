# StraightLegRaise.py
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

def calculate_angle(a, b, c):
    a = np.array(a)  # Shoulder
    b = np.array(b)  # Hip
    c = np.array(c)  # Ankle

    # Calculate the vectors
    vector_1 = a - b  # Shoulder to hip
    vector_2 = c - b  # Ankle to hip

    # Compute the angle between the two vectors using arctan2
    angle = np.arctan2(vector_2[1], vector_2[0]) - np.arctan2(vector_1[1], vector_1[0])

    # Convert angle to degrees
    angle = angle * 180.0 / np.pi

    # Normalize the angle to be between 0 and 360 degrees
    if angle < 0:
        angle += 360

    return angle

def check_leg_straightness(landmarks):
    # Right leg: Hip (24), Knee (26), Ankle (28)
    right_leg_angle = calculate_angle(
        [landmarks[24].x, landmarks[24].y],
        [landmarks[26].x, landmarks[26].y],
        [landmarks[28].x, landmarks[28].y]
    )

    # Left leg: Hip (23), Knee (25), Ankle (27)
    left_leg_angle = calculate_angle(
        [landmarks[23].x, landmarks[23].y],
        [landmarks[25].x, landmarks[25].y],
        [landmarks[27].x, landmarks[27].y]
    )

    # Check if the legs are straight (angle between 170 and 180 degrees)
    is_right_leg_straight = 160 <= right_leg_angle <= 180
    is_left_leg_straight = (160
                            <= left_leg_angle <= 180)

    return is_right_leg_straight, is_left_leg_straight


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

# Initialize variables for counting straight leg raises
right_leg_raise_count = 0
left_leg_raise_count = 0
incorrect_rep_count = 0

rep_total_count = 0

# Initialize leg up and down state variables
right_leg_up = False
left_leg_up = False
right_leg_down = False
left_leg_down = False

# Timer variables
timer = 5  # Changeable timer for each rep
timer_started = False  # Whether the timer has started
timer_paused = False # Whether the timer has paused

paused = False  # Variable to track whether the video is paused

# Define target angles and tolerance
target_angle_up = 210
target_angle_down = 180
angle_tolerance = 10

incorrect_rep_min = 190 # incorrect rep range min
incorrect_rep_max = 200 # incorrect rep range max


# Initialize Tkinter window
root = tk.Tk()
root.title("Straight Leg Raise Detection")
root.geometry("1024x600")  # Set window size to 1024x600

# Create a frame for the video feed
video_frame = tk.Frame(root)
video_frame.pack(side="top")

# Create label to display the video feed
video_label = Label(video_frame)
video_label.pack()

# Create a left frame to contain the counter, timer, and incorrect reps
left_frame = tk.Frame(root)
left_frame.pack(side="left", padx=10, pady=10)

# Create labels for the right and left leg raise counts
right_leg_label = Label(left_frame, text="Right Leg Raises: 0", font=("Helvetica", 12))
right_leg_label.pack(pady=5)

left_leg_label = Label(left_frame, text="Left Leg Raises: 0", font=("Helvetica", 12))
left_leg_label.pack(pady=5)

# Create a label to display the countdown timer
timer_label = Label(left_frame, text=f"Timer: {timer}", font=("Helvetica", 14))
timer_label.pack(pady=5)

# Create a label to display incorrect reps
incorrect_rep_label = Label(left_frame, text=f"Incorrect Reps: {incorrect_rep_count}", font=("Helvetica", 12), fg="red")
incorrect_rep_label.pack(pady=5)

# Add the feedback label for the text
feedback_label = Label(left_frame, text="", font=("Helvetica", 14), fg="red")
feedback_label.pack(pady=5)

# Create a frame for the middle elements (progress bar and Done button)
middle_frame = tk.Frame(root)
middle_frame.pack(side="left", padx=10, pady=10)
# Create a progress bar in the middle
progress_bar = ttk.Progressbar(middle_frame, orient="horizontal", length=300, mode="determinate")
progress_bar.pack(pady=5)

# Create a label to display the percentage in the middle
percentage_label = Label(middle_frame, text="0%", font=("Helvetica", 14))
percentage_label.pack(pady=5)

# Create "Done" button in the middle
done_button = tk.Button(middle_frame, text="Done", command=done_callback)
done_button.pack(pady=5)


# Bind spacebar to toggle pause/resume
root.bind("<space>", toggle_pause)

# Start capturing video from the webcam
# cap = cv2.VideoCapture("train model/correct_straight_leg_raise.mp4")
cap = cv2.VideoCapture(0)

# Set lower resolution to optimize performance
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1024)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

running = True

# Initialize the MediaPipe Pose object globally with optimized parameters
pose = mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)

# Get side argument and reps from the command line
selected_side = sys.argv[2].lower() if len(sys.argv) > 2 else "right"
target_reps = int(sys.argv[3]) if len(sys.argv) > 3 else 10  # Default to 10 reps if not specified

# Show only the label for the selected side
if selected_side == "right":
    left_leg_label.pack_forget()  # Hide left leg label
elif selected_side == "left":
    right_leg_label.pack_forget()  # Hide right leg label

# Add the feedback label for the text
feedback_label = Label(root, text="", font=("Helvetica", 14), fg="red")
feedback_label.pack(pady=5)

incorrect_rep_flag = False
frame_counter = 0  # Initialize frame counter

# Add the check_completion function
def check_completion():
    """Check if the exercise is complete and show a message."""
    if rep_total_count >= target_reps:
        messagebox.showinfo("Exercise Complete", "You have completed the lateral raises!")
        done_callback()


# Feedback display function
def display_feedback(image, feedback_text, color, position=(50, 50)):
    cv2.putText(image, feedback_text, position, cv2.FONT_HERSHEY_SIMPLEX, 1, color, 3)

def show_frame():
    global right_leg_raise_count, left_leg_raise_count, incorrect_rep_count
    global right_leg_up, left_leg_up, right_leg_down, left_leg_down
    global timer_started, timer_paused
    global paused, incorrect_rep_flag
    global rep_total_count, frame_counter

    if not running:
        cap.release()
        cv2.destroyAllWindows()
        return

    if not paused:  # Only process frames if not paused
        ret, frame = cap.read()
        if not ret:
            return

        # Resize the frame to the desired resolution
        frame = cv2.resize(frame, (1024, 480))  # Resize frame to 1024x480

        # Convert the BGR frame to RGB for processing
        image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image.flags.writeable = False

        # Detect the pose and landmarks
        results = pose.process(image)

        # Convert back to BGR for OpenCV
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        # Get the landmark positions if detected
        if results.pose_landmarks:
            landmarks = results.pose_landmarks.landmark
            
            # Validate pose quality - only process if body is fully visible and confident
            pose_valid = PoseValidator.is_pose_valid(landmarks, exercise_name, selected_side, frame.shape)
            
            if not pose_valid:
                # Show warning that full body is not visible
                cv2.putText(image, "Body not fully visible - adjust camera position", 
                           (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            else:
                # Read and log analog data
                analog_reading = read_analog_data()
                if analog_reading is not None:
                    log_analog_data(frame_counter, analog_reading)  # Log data both to Excel and list
                    frame_counter += 1

                # Get straight leg condition
                right_leg_straight, left_leg_straight = check_leg_straightness(landmarks)
                selected_leg_straight = right_leg_straight if selected_side == "right" else left_leg_straight

                if not selected_leg_straight:
                    cv2.putText(image, "Leg must be straight", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
                        # Do not proceed to rep counting or other conditions if leg is not straight
                else:
                # Proceed with your regular code if leg is straight
                # Get coordinates for the selected side (shoulder, hip, ankle)
                    selected_shoulder, selected_hip, selected_ankle = None, None, None
                    if selected_side == "right":
                        selected_shoulder = [landmarks[12].x * frame.shape[1], landmarks[12].y * frame.shape[0]]
                        selected_hip = [landmarks[24].x * frame.shape[1], landmarks[24].y * frame.shape[0]]
                        selected_ankle = [landmarks[28].x * frame.shape[1], landmarks[28].y * frame.shape[0]]
                    elif selected_side == "left":
                        selected_shoulder = [landmarks[11].x * frame.shape[1], landmarks[11].y * frame.shape[0]]
                        selected_hip = [landmarks[23].x * frame.shape[1], landmarks[23].y * frame.shape[0]]
                        selected_ankle = [landmarks[27].x * frame.shape[1], landmarks[27].y * frame.shape[0]]

                    # Calculate the leg raise angle for the selected leg
                    selected_leg_angle = calculate_angle(selected_shoulder, selected_hip, selected_ankle)

                    # Display the angle at the hip for the selected leg
                    cv2.putText(image, f"Angle: {int(selected_leg_angle)}",
                                (int(selected_hip[0]) + 10, int(selected_hip[1]) - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)

                    # Draw the selected leg landmarks (shoulder, hip, and ankle) for the selected side only
                    cv2.circle(image, tuple(np.int32(selected_shoulder)), 5, (0, 255, 0), -1)
                    cv2.circle(image, tuple(np.int32(selected_hip)), 5, (0, 255, 0), -1)
                    cv2.circle(image, tuple(np.int32(selected_ankle)), 5, (0, 255, 0), -1)

                    # Draw lines for the selected side landmarks
                    cv2.line(image, tuple(np.int32(selected_shoulder)), tuple(np.int32(selected_hip)), (0, 255, 0), 2)
                    cv2.line(image, tuple(np.int32(selected_hip)), tuple(np.int32(selected_ankle)), (0, 255, 0), 2)

                    # Check if leg is up and down for counting
                    if target_angle_up - angle_tolerance <= selected_leg_angle <= target_angle_up + angle_tolerance:
                        if not (right_leg_up if selected_side == "right" else left_leg_up):
                            if selected_side == "right":
                                right_leg_up = True
                                incorrect_rep_flag = False
                            else:
                                left_leg_up = True
                                incorrect_rep_flag = False
                            if not timer_started:
                                timer_started = True
                                timer_paused = False
                                update_timer()  # Start non-blocking timer countdown
                        else:
                            # If the leg is already up, continue counting down
                            if timer_paused:
                                timer_paused = False  # Unpause the timer when back in the angle range
                    else:
                        # Pause the timer if leg leaves the angle threshold
                        if timer_started and not timer_paused:
                            timer_paused = True

                    # Display "Good! Wait for the timer to finish!" while the timer is running
                    if timer_started and not timer_paused and timer > 0:
                        cv2.putText(image, "Good! Wait for the timer to finish!", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1,
                                    (0, 255, 0), 3)

                    if target_angle_down - angle_tolerance <= selected_leg_angle <= target_angle_down + angle_tolerance:
                        if selected_side == "right" and right_leg_up:
                            right_leg_down = True
                        elif selected_side == "left" and left_leg_up:
                            left_leg_down = True

                    # If the leg is brought down before the timer hits 0, count as an incorrect rep
                    if right_leg_down or left_leg_down:
                        if timer > 0:  # Leg is down but timer is not 0, incorrect rep
                            rep_total_count += 1
                            incorrect_rep_count += 1
                            incorrect_rep_label.config(text=f"Incorrect Reps: {incorrect_rep_count}")
                            reset_leg_states()  # Reset the leg states
                            cv2.putText(image, "Incorrect Rep! Bring the leg down after the timer.", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
                            reset_timer()  # Reset the timer to 5 seconds after an incorrect rep
                            log_rep(rep_total_count, selected_side, "Incorrect", "Leg down before timer was finished",
                                    analog_reading)
                        elif timer == 0:  # Count correct rep when timer hits 0
                            rep_total_count += 1  # Increment total rep count here
                            if selected_side == "right":
                                right_leg_raise_count += 1
                                right_leg_label.config(text=f"Right Leg Raises: {right_leg_raise_count}")
                            else:
                                left_leg_raise_count += 1
                                left_leg_label.config(text=f"Left Leg Raises: {left_leg_raise_count}")
                            reset_leg_states()  # Reset the leg states for the next rep
                            reset_timer()  # Reset the timer to 5 seconds after a correct rep
                            log_rep(rep_total_count, selected_side, "Correct", analog_reading)
                        feedback_label.config(text="")  # Clear feedback after a rep is counted or leg is down

                    # Show feedback when timer is 0 and leg is not down yet
                    if timer == 0 and not (right_leg_down if selected_side == "right" else left_leg_down):
                         cv2.putText(image, "Bring Down the Leg", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)

                    # Update progress bar and percentage
                    progress = min(max(0, selected_leg_angle - target_angle_down), target_angle_up - target_angle_down)
                    progress_percentage = (progress / (target_angle_up - target_angle_down)) * 100
                    progress_bar['value'] = progress_percentage
                    percentage_label.config(text=f"{int(progress_percentage)}%")

                    # # Check if target reps are reached
                    # if rep_total_count >= target_reps:
                    #     messagebox.showinfo("Exercise Complete", "You have completed the required reps!")
                    #     root.quit()  # Exit the Tkinter window after completion
                    check_completion()

        # Convert the image for Tkinter display
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(image)
        imgtk = ImageTk.PhotoImage(image=img)
        video_label.imgtk = imgtk
        video_label.configure(image=imgtk)

    video_label.after(10, show_frame)

def update_timer():
    global timer, timer_started
    if timer_started and not timer_paused:
        if timer > 0:
            timer -= 1
            timer_label.config(text=f"Timer: {timer}")
            root.after(1000, update_timer)  # Continue countdown every second
        else:
            timer_started = False  # Stop the timer when it reaches 0

def reset_timer():
    global timer, timer_started
    timer = 5
    timer_label.config(text=f"Timer: {timer}")
    timer_started = False  # Reset the timer start flag

def reset_leg_states():
    global right_leg_up, left_leg_up, right_leg_down, left_leg_down
    right_leg_up = left_leg_up = False
    right_leg_down = left_leg_down = False

# Start the video stream and GUI
show_frame()
root.mainloop()