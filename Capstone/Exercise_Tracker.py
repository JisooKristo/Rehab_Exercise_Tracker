import tkinter as tk
from tkinter import messagebox
import os
import sys
import subprocess

# Color theme
COLORS = {
    'primary': '#2563eb',      # Blue
    'primary_hover': '#1d4ed8',
    'secondary': '#f59e0b',    # Amber
    'secondary_hover': '#d97706',
    'success': '#10b981',      # Green
    'success_hover': '#059669',
    'bg': '#f8fafc',           # Light background
    'card_bg': '#ffffff',      # Card/widget background
    'text': '#1e293b',         # Dark text
    'text_light': '#64748b',   # Light text
    'border': '#e2e8f0'        # Border color
}

# Function to create a modern styled button
def create_styled_button(parent, text, command, color='primary', width=25, height=2):
    button = tk.Button(
        parent,
        text=text,
        command=command,
        font=("Segoe UI", 12, "bold"),
        bg=COLORS[color],
        fg='white',
        relief=tk.FLAT,
        width=width,
        height=height,
        cursor='hand2',
        activebackground=COLORS[f'{color}_hover'],
        activeforeground='white'
    )
    # Add hover effect
    button.bind('<Enter>', lambda e: button.config(bg=COLORS[f'{color}_hover']))
    button.bind('<Leave>', lambda e: button.config(bg=COLORS[color]))
    return button

# Function to get the correct path to the script files, whether running from the executable or not
def resource_path(relative_path):
    """ Get the absolute path to the resource, works for PyInstaller bundles """
    if hasattr(sys, '_MEIPASS'):
        # If running from a PyInstaller bundle
        return os.path.join(sys._MEIPASS, relative_path)
    else:
        # If running normally (not bundled), use the directory where GUI.py is located
        script_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(script_dir, relative_path)

# Function to execute the selected exercise script
def execute_script(script_name, username, side, reps, exercise_name):
    try:
        # Use the Python executable from the current virtual environment
        python_exe = sys.executable
        # Pass the username, side, reps, and exercise name as arguments to the script
        subprocess.run([python_exe, script_name, username, side, str(reps), exercise_name], check=True)
    except subprocess.CalledProcessError as e:
        messagebox.showerror("Error", f"Failed to run {script_name}: {str(e)}")

# Function to display the exercise options based on the selected body part
def show_exercises(body_part):
    exercise_var.set('')  # Reset the selected exercise
    exercise_menu['menu'].delete(0, 'end')  # Clear current exercise options

    # Add exercises based on body part selection
    if body_part == "Lower Body":
        for exercise in lower_body_exercises:
            exercise_menu['menu'].add_command(label=exercise, command=tk._setit(exercise_var, exercise))
    elif body_part == "Upper Body":
        for exercise in upper_body_exercises:
            exercise_menu['menu'].add_command(label=exercise, command=tk._setit(exercise_var, exercise))

# Function to show side selection (left or right) after choosing an exercise
def on_exercise_selected(*args):
    pass  # Fields are always visible now

# Function to show the reps input and the start button
def on_side_selected(*args):
    pass  # Fields are always visible now

# Function to start the exercise
def on_start_exercise():
    username = username_entry.get()
    selected_exercise = exercise_var.get()
    selected_side = side_var.get()
    reps = reps_entry.get()

    if not username:
        messagebox.showwarning("Warning", "Please enter your username!")
        return

    if not selected_exercise:
        messagebox.showwarning("Warning", "Please select an exercise!")
        return

    if selected_side == "Select Side":
        messagebox.showwarning("Warning", "Please select Left or Right!")
        return

    if not reps.isdigit() or int(reps) <= 0:
        messagebox.showwarning("Warning", "Please enter a valid number of repetitions!")
        return

    # Mapping exercises to their corresponding script filenames with folder paths
    script_mapping = {
        "Straight Leg Raise": "../lower/StraightLegRaise.py",
        "Hamstring Curls": "../lower/HamstringCurls.py",
        "Bicep Curls": "../upper/BicepCurls.py",
        "Lateral Raises": "../upper/LateralRaises.py",
        "Low Row": "../upper/LowRow.py"
    }

    script_file = script_mapping.get(selected_exercise)
    if script_file:
        script_path = resource_path(script_file)
        if os.path.exists(script_path):
            # Pass the username, side, reps, and exercise name to the script
            execute_script(script_path, username, selected_side.lower(), int(reps), selected_exercise)
        else:
            messagebox.showerror("Error", f"Script for {selected_exercise} not found!")
    else:
        messagebox.showerror("Error", f"Invalid exercise selection!")

# Function to create and show the virtual keyboard
def toggle_virtual_keyboard():
    global keyboard_window

    if not hasattr(toggle_virtual_keyboard, "keyboard_visible"):
        toggle_virtual_keyboard.keyboard_visible = False  # Initialize the state

    if not toggle_virtual_keyboard.keyboard_visible:
        # Create a new Toplevel window for the virtual keyboard
        keyboard_window = tk.Toplevel(root)
        keyboard_window.title("Virtual Keyboard")
        keyboard_window.geometry("800x300")
        keyboard_window.resizable(False, False)

        # Define the keyboard layout
        keyboard_layout = [
            "1234567890",
            "qwertyuiop",
            "asdfghjkl",
            "zxcvbnm",
            " "
        ]

        # Add buttons for each character
        for row in keyboard_layout:
            frame = tk.Frame(keyboard_window, bg=COLORS['card_bg'])
            frame.pack(padx=10, pady=5)
            for char in row:
                button = tk.Button(
                    frame,
                    text=char.upper() if char != ' ' else 'SPACE',
                    width=5,
                    font=("Segoe UI", 11),
                    bg=COLORS['card_bg'],
                    fg=COLORS['text'],
                    relief=tk.RAISED,
                    cursor='hand2',
                    command=lambda c=char: insert_character(c, reps_entry if reps_entry.focus_get() == reps_entry else username_entry)
                )
                button.pack(side="left", padx=2, pady=2)
                button.bind('<Enter>', lambda e, b=button: b.config(bg=COLORS['border']))
                button.bind('<Leave>', lambda e, b=button: b.config(bg=COLORS['card_bg']))

        # Add a Backspace button
        btn_frame = tk.Frame(keyboard_window, bg=COLORS['card_bg'])
        btn_frame.pack(padx=10, pady=5)
        backspace_button = create_styled_button(
            btn_frame,
            "← Backspace",
            lambda: delete_last_character(reps_entry if reps_entry.focus_get() == reps_entry else username_entry),
            color='secondary',
            width=15,
            height=1
        )
        backspace_button.pack(side="left", padx=2)

        # Add a close button
        close_button = create_styled_button(btn_frame, "Close", toggle_virtual_keyboard, color='secondary', width=15, height=1)
        close_button.pack(side="left", padx=2)

        toggle_virtual_keyboard.keyboard_visible = True  # Update the state
    else:
        # Destroy the virtual keyboard window
        if keyboard_window:
            keyboard_window.destroy()
        toggle_virtual_keyboard.keyboard_visible = False  # Update the state

# Function to create and show the virtual numpad
def toggle_virtual_numpad():
    global numpad_window

    if not hasattr(toggle_virtual_numpad, "numpad_visible"):
        toggle_virtual_numpad.numpad_visible = False  # Initialize the state

    if not toggle_virtual_numpad.numpad_visible:
        # Create a new Toplevel window for the virtual numpad
        numpad_window = tk.Toplevel(root)
        numpad_window.title("Virtual Numpad")
        numpad_window.geometry("300x300")
        numpad_window.resizable(False, False)

        # Define the numpad layout
        numpad_layout = [
            "789",
            "456",
            "123",
            "0"
        ]

        # Add buttons for each number
        for row in numpad_layout:
            frame = tk.Frame(numpad_window, bg=COLORS['card_bg'])
            frame.pack(padx=10, pady=5)
            for char in row:
                button = tk.Button(
                    frame,
                    text=char,
                    width=6,
                    font=("Segoe UI", 14, "bold"),
                    bg=COLORS['primary'],
                    fg='white',
                    relief=tk.RAISED,
                    cursor='hand2',
                    command=lambda c=char: insert_character(c, reps_entry)
                )
                button.pack(side="left", padx=5, pady=5)
                button.bind('<Enter>', lambda e, b=button: b.config(bg=COLORS['primary_hover']))
                button.bind('<Leave>', lambda e, b=button: b.config(bg=COLORS['primary']))

        # Add a Backspace button
        btn_frame = tk.Frame(numpad_window, bg=COLORS['card_bg'])
        btn_frame.pack(padx=10, pady=10)
        backspace_button = create_styled_button(btn_frame, "← Backspace", lambda: delete_last_character(reps_entry), color='secondary', width=20, height=1)
        backspace_button.pack(side="left", padx=5)

        # Add a close button
        close_button = create_styled_button(btn_frame, "Close", toggle_virtual_numpad, color='secondary', width=20, height=1)
        close_button.pack(side="left", padx=5)

        toggle_virtual_numpad.numpad_visible = True  # Update the state
    else:
        # Destroy the virtual numpad window
        if numpad_window:
            numpad_window.destroy()
        toggle_virtual_numpad.numpad_visible = False  # Update the state

# Function to insert a character into the specifie
# d entry widget
def insert_character(char, entry_widget):
    entry_widget.insert(tk.END, char)

# Function to delete the last character from the specified entry widget
def delete_last_character(entry_widget):
    current_text = entry_widget.get()
    if current_text:
        entry_widget.delete(len(current_text) - 1, tk.END)

# Define the list of exercises for each body part
lower_body_exercises = ["Straight Leg Raise", "Hamstring Curls"]
upper_body_exercises = ["Bicep Curls", "Lateral Raises", "Low Row"]

# Create the main window
root = tk.Tk()
root.title("Exercise Tracker")
root.geometry("1024x700")
root.resizable(False, False)
root.configure(bg=COLORS['bg'])

# Configure grid - proper layout structure
root.grid_columnconfigure(0, weight=1)
root.grid_rowconfigure(0, weight=0)  # Header
root.grid_rowconfigure(1, weight=1)  # Content (scrollable area)
root.grid_rowconfigure(2, weight=0)  # Footer

# Header section
header_frame = tk.Frame(root, bg=COLORS['primary'], height=80)
header_frame.grid(row=0, column=0, sticky="ew")
header_frame.grid_propagate(False)
header_frame.grid_columnconfigure(0, weight=1)

header_title = tk.Label(
    header_frame,
    text="💪 Exercise Tracker",
    font=("Segoe UI", 28, "bold"),
    bg=COLORS['primary'],
    fg='white'
)
header_title.pack(pady=15)

header_subtitle = tk.Label(
    header_frame,
    text="Select your exercise and track your progress",
    font=("Segoe UI", 11),
    bg=COLORS['primary'],
    fg='white'
)
header_subtitle.pack()

# Content section with padding
content_frame = tk.Frame(root, bg=COLORS['bg'])
content_frame.grid(row=1, column=0, sticky="new", padx=0, pady=0)
content_frame.grid_columnconfigure([0, 1], weight=1)  # Two equal columns
# Don't set row weights - let them take natural height

# Username section (spans full width)
username_card = tk.Frame(content_frame, bg=COLORS['card_bg'], relief=tk.FLAT, bd=0)
username_card.grid(row=0, column=0, columnspan=2, sticky="ew", pady=10, padx=20)
username_card.grid_columnconfigure(0, weight=1)

username_label = tk.Label(
    username_card,
    text="👤 Username",
    font=("Segoe UI", 13, "bold"),
    bg=COLORS['card_bg'],
    fg=COLORS['text']
)
username_label.grid(row=0, column=0, sticky="w", padx=15, pady=(10, 5))

username_entry = tk.Entry(
    username_card,
    font=("Segoe UI", 12),
    width=40,
    relief=tk.FLAT,
    bg='white',
    fg=COLORS['text'],
    bd=1
)
username_entry.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))
username_entry.config(highlightbackground=COLORS['border'], highlightthickness=1)

# Body Part section (left column)
bodypart_card = tk.Frame(content_frame, bg=COLORS['card_bg'], relief=tk.FLAT, bd=0)
bodypart_card.grid(row=1, column=0, sticky="ew", pady=10, padx=(20, 10))
bodypart_card.grid_columnconfigure(0, weight=1)

bodypart_label = tk.Label(
    bodypart_card,
    text="🏋️ Body Part",
    font=("Segoe UI", 13, "bold"),
    bg=COLORS['card_bg'],
    fg=COLORS['text']
)
bodypart_label.grid(row=0, column=0, sticky="w", padx=15, pady=(10, 5))

body_part_var = tk.StringVar(value="Select Body Part")
body_part_menu = tk.OptionMenu(
    bodypart_card,
    body_part_var,
    "Lower Body",
    "Upper Body",
    command=show_exercises
)
body_part_menu.config(
    width=18,
    font=("Segoe UI", 12),
    bg='white',
    fg=COLORS['text'],
    activebackground=COLORS['primary'],
    activeforeground='white',
    relief=tk.FLAT,
    bd=0,
    highlightthickness=0
)
body_part_menu.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))

# Exercise section (right column)
exercise_card = tk.Frame(content_frame, bg=COLORS['card_bg'], relief=tk.FLAT, bd=0)
exercise_card.grid(row=1, column=1, sticky="ew", pady=10, padx=(10, 20))
exercise_card.grid_columnconfigure(0, weight=1)

exercise_label = tk.Label(
    exercise_card,
    text="🎯 Exercise",
    font=("Segoe UI", 13, "bold"),
    bg=COLORS['card_bg'],
    fg=COLORS['text']
)
exercise_label.grid(row=0, column=0, sticky="w", padx=15, pady=(10, 5))

exercise_var = tk.StringVar(value="Select Exercise")
exercise_var.trace('w', on_exercise_selected)
exercise_menu = tk.OptionMenu(exercise_card, exercise_var, "Select Exercise")
exercise_menu.config(
    width=18,
    font=("Segoe UI", 12),
    bg='white',
    fg=COLORS['text'],
    activebackground=COLORS['primary'],
    activeforeground='white',
    relief=tk.FLAT,
    bd=0,
    highlightthickness=0
)
exercise_menu.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))

# Side selection section (left column)
side_card = tk.Frame(content_frame, bg=COLORS['card_bg'], relief=tk.FLAT, bd=0)
side_card.grid(row=2, column=0, sticky="ew", pady=10, padx=(20, 10))
side_card.grid_columnconfigure(0, weight=1)

side_label = tk.Label(
    side_card,
    text="↔️ Side",
    font=("Segoe UI", 13, "bold"),
    bg=COLORS['card_bg'],
    fg=COLORS['text']
)
side_label.grid(row=0, column=0, sticky="w", padx=15, pady=(10, 5))

side_var = tk.StringVar(value="Select Side")
side_var.trace('w', on_side_selected)
side_menu = tk.OptionMenu(side_card, side_var, "Left", "Right")
side_menu.config(
    width=18,
    font=("Segoe UI", 12),
    bg='white',
    fg=COLORS['text'],
    activebackground=COLORS['primary'],
    activeforeground='white',
    relief=tk.FLAT,
    bd=0,
    highlightthickness=0
)
side_menu.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))

# Reps section (right column)
reps_card = tk.Frame(content_frame, bg=COLORS['card_bg'], relief=tk.FLAT, bd=0)
reps_card.grid(row=2, column=1, sticky="ew", pady=10, padx=(10, 20))
reps_card.grid_columnconfigure(0, weight=1)

reps_label = tk.Label(
    reps_card,
    text="🔄 Repetitions",
    font=("Segoe UI", 13, "bold"),
    bg=COLORS['card_bg'],
    fg=COLORS['text']
)
reps_label.grid(row=0, column=0, sticky="w", padx=15, pady=(10, 5))

reps_entry = tk.Entry(
    reps_card,
    font=("Segoe UI", 14, "bold"),
    width=20,
    relief=tk.FLAT,
    bg='white',
    fg=COLORS['primary'],
    bd=1,
    justify='center'
)
reps_entry.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))
reps_entry.config(highlightbackground=COLORS['border'], highlightthickness=1)

# Initially hide certain sections
# (All fields are now visible by default)

# Button section (spans both columns)
button_frame = tk.Frame(content_frame, bg=COLORS['bg'])
button_frame.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(20, 10), padx=20)
button_frame.grid_columnconfigure([0], weight=1)

start_button = create_styled_button(
    button_frame,
    "▶ Start Exercise",
    on_start_exercise,
    color='success',
    width=40,
    height=2
)
start_button.grid(row=0, column=0, sticky="ew")

# Controls section (spans both columns)
controls_frame = tk.Frame(content_frame, bg=COLORS['bg'])
controls_frame.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 20), padx=20)
controls_frame.grid_columnconfigure([0, 1], weight=1)

keyboard_button = create_styled_button(
    controls_frame,
    "⌨️ Keyboard",
    toggle_virtual_keyboard,
    color='secondary',
    width=19,
    height=1
)
keyboard_button.grid(row=0, column=0, padx=5)

numpad_button = create_styled_button(
    controls_frame,
    "🔢 Numpad",
    toggle_virtual_numpad,
    color='secondary',
    width=19,
    height=1
)
numpad_button.grid(row=0, column=1, padx=5)

# Footer
footer_frame = tk.Frame(root, bg=COLORS['text_light'], height=30)
footer_frame.grid(row=2, column=0, sticky="sew")
footer_frame.grid_propagate(False)

footer_label = tk.Label(
    footer_frame,
    text="💪 Powered by Exercise Tracker | Created with Python",
    font=("Segoe UI", 9),
    bg=COLORS['text_light'],
    fg='white'
)
footer_label.pack(pady=5)

# Run the main loop
root.mainloop()