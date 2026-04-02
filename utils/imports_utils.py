"""
Centralized imports for all exercise scripts.
This eliminates duplicate imports across all exercise files.
"""

# ============== Computer Vision & ML ==============
import cv2
import mediapipe as mp

# MediaPipe will be initialized by each script as needed
# because mp.solutions availability depends on version

# ============== Numerical Computing ==============
import numpy as np

# ============== GUI & Visualization ==============
import tkinter as tk
from tkinter import Label, messagebox, ttk
from tkinter.ttk import Progressbar
from PIL import Image, ImageTk

# ============== Data Processing & Excel ==============
from openpyxl.chart import ScatterChart, Reference, Series
import random
from datetime import datetime

# ============== System & Hardware ==============
import sys
import os
import serial

# ============== Custom Utilities ==============
from email_utils import send_exercise_data_email
from excel_utils import ExerciseExcelLogger
from pose_validation import PoseValidator

# ============== Export convenient aliases ==============
# For easier access to commonly used modules
__all__ = [
    # CV2
    'cv2',
    # MediaPipe
    'mp',
    # NumPy
    'np',
    # Tkinter
    'tk',
    'ttk',
    'Label',
    'messagebox',
    'Progressbar',
    'Image',
    'ImageTk',
    # Excel
    'ScatterChart',
    'Reference',
    'Series',
    # Utilities
    'random',
    'datetime',
    'sys',
    'os',
    'serial',
    'send_exercise_data_email',
    'ExerciseExcelLogger',
]

# Initialize MediaPipe solutions for use in scripts
# This ensures mp.solutions.pose and mp.solutions.drawing_utils are available
try:
    _mp_pose = mp.solutions.pose
    _mp_drawing = mp.solutions.drawing_utils
    __all__.extend(['_mp_pose', '_mp_drawing'])
except (AttributeError, ImportError):
    # Fallback if solutions not available in this version
    pass
