"""
Centralized Excel Utility Module for Exercise Tracking
Handles creation and management of Excel files for exercise data logs
"""

import os
from datetime import datetime
from openpyxl import Workbook

class ExerciseExcelLogger:
    """
    Manages Excel file creation and logging for exercise tracking
    """
    
    # Mapping of exercise names to folder names and sheet titles
    EXERCISE_CONFIG = {
        "Bicep Curls": {
            "folder": "Bicep_Curls_Data",
            "sheet_title": "Bicep Curl Data"
        },
        "Hamstring Curls": {
            "folder": "Hamstring_Curls_Data",
            "sheet_title": "Hamstring Curl Data"
        },
        "Lateral Raises": {
            "folder": "Lateral_Raises_Data",
            "sheet_title": "Lateral Raise Data"
        },
        "Straight Leg Raise": {
            "folder": "Straight_Leg_Raise_Data",
            "sheet_title": "Straight Leg Raise Data"
        },
        "Low Row": {
            "folder": "Low_Row_Data",
            "sheet_title": "Low Row Data"
        }
    }

    def __init__(self, username, exercise_name):
        """
        Initialize the Excel logger
        
        Args:
            username (str): Username for the exercise session
            exercise_name (str): Name of the exercise (e.g., "Bicep Curls")
        """
        self.username = username
        self.exercise_name = exercise_name
        
        # Validate exercise name
        if exercise_name not in self.EXERCISE_CONFIG:
            raise ValueError(f"Unknown exercise: {exercise_name}")
        
        config = self.EXERCISE_CONFIG[exercise_name]
        self.folder_path = os.path.join(os.path.expanduser("~/Desktop"), config["folder"])
        self.sheet_title = config["sheet_title"]
        
        # Create folder if it doesn't exist
        if not os.path.exists(self.folder_path):
            os.makedirs(self.folder_path)
        
        # Create workbook and setup sheets
        self._create_workbook()

    def _create_filename(self):
        """Generate a unique Excel filename with timestamp"""
        current_time = datetime.now().strftime("%H-%M-%S")
        current_date = datetime.now().strftime("%Y-%m-%d")
        # Convert exercise name to lower case with underscores
        exercise_slug = self.exercise_name.lower().replace(" ", "_")
        return f"{self.username}_{exercise_slug}_{current_time}_{current_date}.xlsx"

    def _create_workbook(self):
        """Create and initialize a new workbook with proper sheets"""
        self.workbook = Workbook()
        
        # Setup Rep Data sheet
        self.rep_sheet = self.workbook.active
        self.rep_sheet.title = self.sheet_title
        self.rep_sheet.append(["Rep Number", "Side", "Type", "Reason"])
        
        # Setup Analog Data sheet
        self.analog_sheet = self.workbook.create_sheet(title="Analog Data")
        self.analog_sheet.append(["Frame Number", "Analog Data"])
        
        # Get full path
        self.excel_file = os.path.join(self.folder_path, self._create_filename())

    def get_workbook(self):
        """Return the workbook object"""
        return self.workbook

    def get_rep_sheet(self):
        """Return the rep data sheet"""
        return self.rep_sheet

    def get_analog_sheet(self):
        """Return the analog data sheet"""
        return self.analog_sheet

    def get_excel_file_path(self):
        """Return the full path to the Excel file"""
        return self.excel_file

    def get_folder_path(self):
        """Return the folder path for this exercise"""
        return self.folder_path

    def log_rep(self, rep_number, side, rep_type, reason=""):
        """Log a rep to the rep data sheet"""
        self.rep_sheet.append([rep_number, side, rep_type, reason])

    def log_analog_data(self, frame_number, analog_data):
        """Log analog data to the analog data sheet"""
        self.analog_sheet.append([frame_number, analog_data])

    def log_session_start(self):
        """Log the session start time"""
        start_time = datetime.now().strftime("%H:%M:%S")
        start_date = datetime.now().strftime("%Y-%m-%d")
        self.rep_sheet.append([f"Started - Time: {start_time}, Date: {start_date}"])
        self.save()

    def log_session_end(self):
        """Log the session end time"""
        end_time = datetime.now().strftime("%H:%M:%S")
        end_date = datetime.now().strftime("%Y-%m-%d")
        self.rep_sheet.append([f"Ended - Time: {end_time}, Date: {end_date}"])
        self.save()

    def save(self):
        """Save the workbook"""
        self.workbook.save(self.excel_file)

    def get_config_info(self):
        """Get configuration information for display/debugging"""
        return {
            "username": self.username,
            "exercise_name": self.exercise_name,
            "folder_path": self.folder_path,
            "excel_file": self.excel_file,
            "sheet_title": self.sheet_title
        }
