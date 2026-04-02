# HamstringCurls.py
import cv2
import mediapipe as mp
import numpy as np
import sys
import tkinter as tk
from tkinter import Label, messagebox
from tkinter.ttk import Progressbar
from PIL import Image, ImageTk
from openpyxl import Workbook
import os
from datetime import datetime
import serial  # Import serial for communication with ESP32
from openpyxl.chart import ScatterChart, Reference, Series

# Initialize MediaPipe Pose and Drawing utils
mp_drawing = mp.solutions.drawing_utils
mp_pose = mp.solutions.pose

# Set the target angles for hamstring curls
target_up_angle = 80  # Target angle when the leg is up
target_down_angle = 170  # Target angle when the leg is down
angle_tolerance = 10  # Allowable deviation from the target angles (in degrees)

# Define incorrect rep range
incorrect_rep_min = 100  # Minimum angle for incorrect rep range
incorrect_rep_max = 150  # Maximum angle for incorrect rep range

# # Create a folder named 'Bicep_Curls_Data' in the current directory if it doesn't exist
# folder_path = "Hamstring_Curls_Data"
# if not os.path.exists(folder_path):
#     os.makedirs(folder_path)

# Create a folder named 'Hamstring_Curls_Data' on the home screen if it doesn't exist
home_path = os.path.expanduser("~/Desktop")  # Path to the user's Desktop (home screen)
folder_path = os.path.join(home_path, "Hamstring_Curls_Data")
if not os.path.exists(folder_path):
    os.makedirs(folder_path)

username = sys.argv[1]

def create_excel_filename(username):
    current_time = datetime.now().strftime("%H-%M-%S")
    current_date = datetime.now().strftime("%Y-%m-%d")
    return f"{username}_hamstring_curl_{current_time}_{current_date}.xlsx"

# Generate a unique Excel filename
excel_file = os.path.join(folder_path, create_excel_filename(username))


# Create a new Excel workbook and sheet
wb = Workbook()
rep_sheet = wb.active
rep_sheet.title = "Bicep Curl Data"
rep_sheet.append(["Rep Number", "Side", "Type", "Reason", "Analog Data" ])  # Adding headers

# Create a new sheet for continuous analog data logging
analog_sheet = wb.create_sheet(title="Analog Data")
analog_sheet.append(["Frame Number", "Analog Data"]) # Adding headers


# Function to log the start of a session with time and date
def log_start():
    start_time = datetime.now().strftime("%H:%M:%S")
    start_date = datetime.now().strftime("%Y-%m-%d")
    rep_sheet.append([f"Started - Time: {start_time}, Date: {start_date}"])
    wb.save(excel_file)  # Save after logging start

# Function to log the end of a session with time and date
def log_end():
    end_time = datetime.now().strftime("%H:%M:%S")
    end_date = datetime.now().strftime("%Y-%m-%d")
    rep_sheet.append([f"Ended - Time: {end_time}, Date: {end_date}"])
    wb.save(excel_file)  # Save after logging end

# Function to log reps to Excel (now with a reason argument)
def log_rep(rep_number, side, rep_type, analog_data, reason=""):
    rep_sheet.append([rep_number, side, rep_type, analog_data, reason])
    wb.save(excel_file)  # Save after each rep log


# Function to log continuous analog data
def log_analog_data(frame_number, analog_data):
    analog_sheet.append([frame_number, analog_data])
    wb.save(excel_file)  # Save continuously as data comes in

# Initialize serial communication with ESP32
# ser = serial.Serial('COM4', 115200, timeout=1)  # Adjust 'COM3' for your
ser = serial.Serial('/dev/ttyACM0', 115200, timeout=1)  # Adjust 'COM3' for your port

# Function to read analog data from ESP32
def read_analog_data():
    if ser.in_waiting > 0:
        try:
            data = ser.readline().decode('utf-8').strip()
            return float(data)  # Convert to float
        except ValueError:
            return None  # Handle invalid data
    return None

# Initialize a list to store analog readings for plotting
analog_data_list = []

def create_scatter_plot_in_excel(sheet):
    # Create a scatter chart
    scatter_chart = ScatterChart()
    scatter_chart.title = "Analog Data Scatter Plot"
    scatter_chart.style = 13  # Predefined chart style
    scatter_chart.x_axis.title = "Frame Number"
    scatter_chart.y_axis.title = "Analog Data"

    # Define the data (Frame Number in column A, Analog Data in column B)
    x_values = Reference(sheet, min_col=1, min_row=2, max_row=sheet.max_row)  # Frame Number
    y_values = Reference(sheet, min_col=2, min_row=2, max_row=sheet.max_row)  # Analog Data

    # Create a series for the scatter plot
    series = Series(y_values, x_values, title="Analog Data")
    scatter_chart.series.append(series)

    # Position the chart in the sheet (you can adjust this position)
    sheet.add_chart(scatter_chart, "E2")

# After logging the analog data and once the session is complete, call this function
create_scatter_plot_in_excel(analog_sheet)
wb.save(excel_file)



# Function to calculate the angle between three points
def calculate_angle(a, b, c):
    a, b, c = np.array(a), np.array(b), np.array(c)
    vector_1, vector_2 = a - b, c - b
    angle = np.arctan2(vector_2[1], vector_2[0]) - np.arctan2(vector_1[1], vector_1[0])
    angle = np.degrees(angle) % 360
    return angle if angle <= 180 else 360 - angle

# Function to close the application
def done_callback():
    global running
    running = False
    log_end()  # Log session end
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
# cap = cv2.VideoCapture("train model/Hamstring_Curl.mp4")
cap = cv2.VideoCapture(0) # Use webcam
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# Set lower resolution to optimize performance
frame_width = 1024
frame_height = 480
cap.set(cv2.CAP_PROP_FRAME_WIDTH, frame_width)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, frame_height)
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
        frame = cv2.resize(frame, (1024, 480))  # Resize frame to 1024x480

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

            # Read and log analog data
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

            if leg_states[selected_side] == 'down' and incorrect_rep_min <= leg_angle <= incorrect_rep_max:
                leg_incorrect[selected_side] = True  # Flag the rep as incorrect

            if target_down_angle - angle_tolerance <= leg_angle <= target_down_angle + angle_tolerance:  # Leg down
                if leg_states[selected_side] == 'up' and not leg_incorrect[selected_side]:
                    total_reps += 1
                    curl_counts[selected_side] += 1
                    right_leg_label.config(text=f"Right Leg Curls: {curl_counts['right']}")
                    left_leg_label.config(text=f"Left Leg Curls: {curl_counts['left']}")
                    log_rep(total_reps, selected_side, "correct", analog_reading)
                elif leg_incorrect[selected_side]:
                    total_reps += 1
                    incorrect_counts[selected_side] += 1
                    right_incorrect_label.config(text=f"Right Incorrect Curls: {incorrect_counts['right']}")
                    left_incorrect_label.config(text=f"Left Incorrect Curls: {incorrect_counts['left']}")
                    log_rep(total_reps, selected_side, "incorrect", analog_reading, "Did not Reach" )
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