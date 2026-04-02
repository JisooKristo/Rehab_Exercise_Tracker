# Excel File Centralization Guide

## Overview
All exercise data logging has been centralized into a single `ExcelExcelLogger` class in `excel_utils.py`. This eliminates code duplication and makes the system more user-friendly and maintainable.

## Files Modified

### 1. **excel_utils.py** (NEW)
Centralized module that handles:
- ✅ Automatic folder creation for each exercise on Desktop
- ✅ Automatic filenames with timestamp (username, exercise, time, date)
- ✅ Workbook creation with proper sheets (Rep Data + Analog Data)
- ✅ Logging methods for reps, analog data, session start/end

**Key Features:**
```python
# Initialize (done automatically by exercise scripts)
logger = ExerciseExcelLogger(username="john", exercise_name="Bicep Curls")

# Log data
logger.log_rep(1, "right", "correct")
logger.log_analog_data(frame_num, reading)
logger.log_session_start()
logger.log_session_end()

# Save and retrieve
logger.save()
logger.get_excel_file_path()
logger.get_folder_path()
```

### 2. **GUI.py** (Updated)
Now passes **4 parameters** to exercise scripts instead of 3:
```
python exercise.py [username] [side] [reps] [exercise_name]
```

**Example:**
```
python BicepCurls.py "john" "left" 10 "Bicep Curls"
```

### 3. **Exercise Scripts** (All Updated)
- ✅ StraightLegRaise.py
- ✅ BicepCurls.py
- ✅ HamstringCurls.py
- ✅ LateralRaises.py

**Changes in each script:**
- Import: `from excel_utils import ExerciseExcelLogger`
- Initialize: `excel_logger = ExerciseExcelLogger(username, exercise_name)`
- Logging calls now use `excel_logger.log_*()` methods
- Removed all hardcoded folder paths and file creation code

### 4. **email_utils.py** (Already Centralized)
Email sending is handled centrally without duplication.

---

## Automated File Organization

When users complete an exercise, Excel files are automatically saved to:

```
C:\Users\<YourUsername>\Desktop\
├── Bicep_Curls_Data/
│   ├── john_bicep_curls_10-30-45_2026-04-01.xlsx
│   └── jane_bicep_curls_11-15-22_2026-04-01.xlsx
├── Hamstring_Curls_Data/
│   └── john_hamstring_curls_09-20-15_2026-04-01.xlsx
├── Lateral_Raises_Data/
│   └── jane_lateral_raises_14-45-30_2026-04-01.xlsx
└── Straight_Leg_Raise_Data/
    └── john_Straight_Leg_raise_16-22-10_2026-04-01.xlsx
```

**Filename Format:**
```
{username}_{exercise_name_lowercase}_{HH-MM-SS}_{YYYY-MM-DD}.xlsx
```

---

## Excel File Structure

Each generated Excel file contains **2 sheets**:

### Sheet 1: [Exercise Name] Data
Logs detailed rep information:
| Rep Number | Side | Type | Reason |
|-----------|------|------|--------|
| Started - Time: 14:30:00, Date: 2026-04-01 | | | |
| 1 | right | correct | |
| 2 | right | incorrect | Did not reach |
| ... | ... | ... | ... |
| Ended - Time: 14:35:22, Date: 2026-04-01 | | | |

### Sheet 2: Analog Data
Logs sensor/frame data:
| Frame Number | Analog Data |
|-------------|-------------|
| 0 | 567.89 |
| 1 | 568.34 |
| 2 | 569.12 |
| ... | ... |

---

## Benefits of Centralization

1. **🎯 Single Source of Truth**: All Excel logic in one place
2. **📁 Automatic Organization**: Folders created automatically, files organized by exercise
3. **⏰ Consistent Naming**: All files follow same naming convention with timestamps
4. **🔄 Easy Maintenance**: Update Excel handling in one file, affects all exercises
5. **📊 Flexible Configuration**: Easy to add new exercises via `EXERCISE_CONFIG` dictionary
6. **👤 User-Friendly**: Filenames include username automatically from GUI input

---

## Adding a New Exercise

To add a new exercise (e.g., "Leg Press"):

1. **Update `excel_utils.py`:**
```python
EXERCISE_CONFIG = {
    # ... existing exercises ...
    "Leg Press": {
        "folder": "Leg_Press_Data",
        "sheet_title": "Leg Press Data"
    }
}
```

2. **Update `GUI.py`:**
```python
script_mapping = {
    # ... existing mappings ...
    "Leg Press": "LegPress.py"
}

upper_body_exercises = ["Bicep Curls", "Lateral Raises", "Leg Press"]
```

3. **Create `LegPress.py`:**
   - Copy from `BicepCurls.py`
   - Modify pose detection logic as needed
   - Excel logging works automatically!

---

## Testing

To test the new centralized system:

```bash
# Open a terminal in your Capstone_2 folder
cd "c:\Users\luism\Downloads\OneDrive_2026-04-01 (1)\Capstone_2 (1)"

# Run GUI
.\.venv\Scripts\python.exe GUI.py

# In GUI:
# 1. Enter username: "test_user"
# 2. Select Body Part: "Upper Body"
# 3. Select Exercise: "Bicep Curls"
# 4. Select Side: "Left"
# 5. Enter Reps: "5"
# 6. Click "Start Exercise"

# Excel file will be saved to:
# C:\Users\<YourUsername>\Desktop\Bicep_Curls_Data\test_user_bicep_curls_XX-XX-XX_2026-04-01.xlsx
```

---

## Summary of Changes

| Aspect | Before | After |
|--------|--------|-------|
| Excel creation code | Duplicated in each script (500+ lines) | Centralized in excel_utils.py |
| File naming | Manual, inconsistent | Automatic based on username + exercise |
| Folder management | Manual `os.makedirs()` in each script | Automatic in ExerciseExcelLogger |
| Logging functions | Different implementations per script | Unified excel_logger methods |
| Parameter passing | 3 args (username, side, reps) | 4 args (+ exercise_name from GUI) |
| Maintenance | Update each file separately | Update one central module |

---

## Questions?

If you need to:
- **Modify Excel structure**: Edit `excel_utils.py`
- **Add a new exercise**: Update `EXERCISE_CONFIG` in `excel_utils.py` and `GUI.py`
- **Change email behavior**: Edit `email_utils.py`
- **Update GUI**: Edit `GUI.py`
