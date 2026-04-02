"""
POSE VALIDATION IMPLEMENTATION GUIDE
=====================================

This guide shows how to add pose validation to your exercise files.

The Problem:
- MediaPipe detects "landmarks" even when the user is partially or fully out of frame
- This causes false rep counts and glitchy behavior with nonsensical joint positions
- Solution: Validate landmarks before processing them

Implementation Steps:
====================

1. The pose_validation utility is already created at: utils/pose_validation.py
   - Checks landmark visibility
   - Validates landmarks are within frame bounds
   - Checks physical plausibility of detected joints
   
2. Update imports (already done in imports_utils.py):
   from pose_validation import PoseValidator

3. Replace your pose detection check from:
   
   BEFORE:
   ------
   if results.pose_landmarks:
       landmarks = results.pose_landmarks.landmark
       # Process all landmarks immediately
       # ... RIGHT ARM PROCESSING CODE ...
       # ... LEFT ARM PROCESSING CODE ...
       check_completion()

   AFTER:
   ------
   if results.pose_landmarks:
       landmarks = results.pose_landmarks.landmark
       
       # VALIDATE POSE QUALITY FIRST
       if not PoseValidator.is_pose_valid(landmarks, exercise_name, selected_side, frame.shape):
           cv2.putText(image, "Body not fully visible - adjust camera", 
                      (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
       else:
           # INDENT all processing code here with 4 more spaces
           # ... RIGHT ARM PROCESSING CODE ... (indented)
           # ... LEFT ARM PROCESSING CODE ... (indented)
           check_completion() # (indented)

IMPORTANT: All code that performs rep counting must be indented one additional level
under the `else:` block to ensure it only runs when pose is valid.

Expected Results:
=================
✓ No more glitchy landmark detection when user is partially out of frame
✓ No false rep counts when full body is not visible
✓ Clear warning message telling user to adjust camera position
✓ Rock-solid rep counting when user is properly positioned

Files to Update:
================
1. lower/StraightLegRaise.py - Same pattern
2. lower/HamstringCurls.py - Same pattern
3. upper/BicepCurls.py - Same pattern (partially done)
4. upper/LateralRaises.py - Same pattern

Debug Info:
===========
If you want to see confidence scores add:
    confidence = PoseValidator.get_confidence_score(landmarks, exercise_name, selected_side)
    print(f"Pose confidence: {confidence:.2f}")

Adjust visibility threshold if needed (default 0.5):
    if not PoseValidator.is_pose_valid(landmarks, exercise_name, selected_side, frame.shape, visibility_threshold=0.7):
        # More strict validation
"""
