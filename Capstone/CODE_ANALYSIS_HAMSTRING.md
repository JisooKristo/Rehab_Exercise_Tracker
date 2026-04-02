# HamstringCurls.py Code Analysis

## Overall Assessment: ⚠️ GOOD FOUNDATION BUT HAS CRITICAL ISSUES

Your system works but has logic gaps that could cause incorrect rep counting. Here's a detailed breakdown:

---

## ✅ WHAT'S WORKING WELL

### 1. **Angle Calculation** 
```python
def calculate_angle(a, b, c):
    # Uses hip-knee-ankle joints
    # Correctly calculates angle using arctan2
```
- ✅ Uses proper hip-knee-ankle landmarks (points 23/24, 25/26, 27/28)
- ✅ Angle calculation is mathematically sound
- ✅ Returns value between 0-180 degrees (normalized)

### 2. **Visual Feedback**
- ✅ Shows current angle on screen
- ✅ Draws joint circles and connecting lines
- ✅ Provides "Good job!" message for correct positions

### 3. **Data Logging**
- ✅ Logs both correct and incorrect reps
- ✅ Tracks analog data per frame
- ✅ Saves everything to Excel

---

## ❌ CRITICAL ISSUES

### 1. **State Machine Not Initialized Properly**
```python
leg_states = {'right': None, 'left': None}  # ❌ PROBLEM
```

**Issue:** The initial state is `None`, not `'down'`. This causes issues at startup.

**Scenario:**
- Exercise starts
- User's leg is at rest (down position, ~160°)
- System can't count a rep until leg goes UP first
- If user never goes to UP position first, rep won't count

**Fix:** Initialize to 'down'
```python
leg_states = {'right': 'down', 'left': 'down'}  # ✅ CORRECT
```

---

### 2. **Incomplete State Transition Logic**
```python
# Current code checks these conditions separately:
if target_up_angle - tolerance <= angle <= target_up_angle + tolerance:
    leg_states[side] = 'up'
    leg_incorrect[side] = False

if target_down_angle - tolerance <= angle <= target_down_angle + tolerance:
    # Count rep here
```

**Issue:** No explicit check for leaving the UP position and reaching DOWN. There's a gap!

**Example Timeline:**
```
Frame 1: angle=90°   → leg_states='up', leg_incorrect=False ✓
Frame 2: angle=95°   → stays 'up' (still within tolerance)
Frame 3: angle=120°  → NOT in up tolerance, NOT in incorrect range, NOT in down tolerance
         → STATE IS STUCK! Leg won't reach down for rep count
Frame 4: angle=160°  → NOW in down tolerance, rep counted ✓
```

---

### 3. **Confusing Incorrect Rep Range**
```python
target_up_angle = 90
target_down_angle = 160
incorrect_rep_min = 100
incorrect_rep_max = 150
```

**Issue:** This overlap is confusing:
```
        90 (up)
        |
   100-150 (incorrect range) ← What does this mean?
        |
       160 (down)
```

**Questions:**
- Why is 100-150 "incorrect"? 
- Does it mean "didn't reach 90"?
- Does it mean "partial squat"?
- What if the angle dips to 125? Is that incorrect?

**Better approach:**
```python
target_up_angle = 90
target_down_angle = 160
INSUFFICIENT_DEPTH = 110  # Didn't bend legs enough
```

---

### 4. **No Rep Completion Guarantee**
Current logic:
```python
if leg_states[side] == 'up' and not leg_incorrect[side]:
    # Count correct rep
elif leg_incorrect[side]:
    # Count incorrect rep
```

**Problem:** What if user goes UP but never comes back DOWN? 
- The rep is never counted
- The state stays 'up'
- User is stuck

**Better:** Should have a timeout or a "rep timeout" mechanism.

---

### 5. **No Debounce Between Reps**
```python
if target_down_angle - angle_tolerance <= leg_angle <= target_down_angle + angle_tolerance:
    if leg_states[selected_side] == 'up' and not leg_incorrect[selected_side]:
        total_reps += 1  # ← Counts immediately
```

**Issue:** If user is in down position and shivers/vibrates (muscle fatigue), 
it might trigger a new rep count.

**Example:**
```
Frame 1: angle=160° → counted as rep 1
Frame 2: angle=158° → still in tolerance
Frame 3: angle=162° → still in tolerance  
Frame 4: angle=159° → counted as rep 2 (DOUBLE COUNT!)
```

**Fix:** Add a "just_completed_rep" flag with a frame counter

---

### 6. **Progress Bar Logic Assumes Linear Movement**
```python
down_progress = min(100, max(0, ((leg_angle - target_up_angle) / 
                   (target_down_angle - target_up_angle)) * 100))
```

**Issue:** This assumes smooth linear motion from 90° to 160°, but in reality:
- Users might shake/vibrate
- Angle might jump around due to pose estimation jitter
- Progress bar might flicker

---

## 📊 STATE MACHINE FLOW (CURRENT)

```
START: leg_states = None  ❌ WRONG

        ↓
    Detect angle 90°?
        ├─ YES → leg_states = 'up' ✓
        └─ NO → leg_states stays None ❌
        
    In range 100-150° (down state)?
        ├─ YES → leg_incorrect = True
        └─ NO
        
    Detect angle 160°?
        ├─ YES → Count rep (if 'up' and not incorrect)
        └─ NO → No change
```

---

## 📊 RECOMMENDED STATE MACHINE FLOW

```
START: leg_states = 'down', rep_just_counted = False

        Down (160°)
            ↓
        User bends leg
            ↓
        Detects < 110° (insufficient)?
            ├─ YES → flag incomplete
            └─ NO → continue
            ↓
        Up (90°)
            ↓
        User extends leg
            ↓
        Rep counted ✓
            ↓
        rep_just_counted = True (debounce for 30 frames)
            ↓
        Back to Down (160°)
            ↓
        Repeat
```

---

## 🔧 RECOMMENDED FIXES (Priority Order)

### Priority 1: Fix Initial State
```python
# BEFORE:
leg_states = {'right': None, 'left': None}

# AFTER:
leg_states = {'right': 'down', 'left': 'down'}
```

### Priority 2: Add Debounce/Rep Cooldown
```python
# Add new variable
last_rep_frame = {'right': -100, 'left': -100}
DEBOUNCE_FRAMES = 30  # Require 30 frames between reps

# In rep counting logic:
if leg_states[selected_side] == 'up' and \
   not leg_incorrect[selected_side] and \
   frame_counter - last_rep_frame[selected_side] > DEBOUNCE_FRAMES:
    
    total_reps += 1
    curl_counts[selected_side] += 1
    last_rep_frame[selected_side] = frame_counter
    log_rep(total_reps, selected_side, "correct")
```

### Priority 3: Improve State Transitions
```python
# Add explicit state tracking
if target_up_angle - angle_tolerance <= leg_angle <= target_up_angle + angle_tolerance:
    leg_states[selected_side] = 'up'
    leg_incorrect[selected_side] = False
    
elif target_down_angle - angle_tolerance <= leg_angle <= target_down_angle + angle_tolerance:
    # Only count rep if coming FROM 'up' state
    if leg_states[selected_side] == 'up':
        # COUNT REP HERE
        pass
    leg_states[selected_side] = 'down'

elif target_up_angle + angle_tolerance < leg_angle < target_down_angle - angle_tolerance:
    # Check if in "incomplete" range
    if target_up_angle + 20 < leg_angle < target_up_angle + 40:  # Partial bend
        leg_incorrect[selected_side] = True
```

### Priority 4: Rename Incorrect Range
```python
# BEFORE (confusing):
incorrect_rep_min = 100
incorrect_rep_max = 150

# AFTER (clear):
INSUFFICIENT_DEPTH_MIN = 100   # Too high (didn't bend enough)
INSUFFICIENT_DEPTH_MAX = 110   # Still in "partial" zone
```

---

## 📈 ANGLE REFERENCE TABLE

For **Hamstring Curls** (sitting or lying pose):

| Position | Angle Range | What it means |
|----------|------------|---------------|
| 80-100° | **UP (Curled)** | Leg fully bent, good contraction |
| 100-110° | ⚠️ Partial | Didn't curl enough |
| 110-150° | Transitional | Between up and down |
| 150-180° | **DOWN (Extended)** | Leg fully straight, resting |

---

## SUMMARY RECOMMENDATION

### Current System Score: **6/10**
- ✅ Pose detection works
- ✅ Angle calculation is correct
- ✅ Visual feedback is good
- ❌ State machine has gaps
- ❌ No debounce between reps
- ❌ Initial state is wrong
- ❌ Confusing angle ranges

### If you implement Priority 1 & 2: **Score becomes 8/10** ✨

Would you like me to implement these fixes? I can update the code with:
1. Proper state initialization
2. Debounce mechanism
3. Clearer incorrect rep detection
4. Better state transition logic
