"""
Pose validation utility for reliable MediaPipe pose detection.
Prevents false positives when user is not fully visible or body is partially out of frame.
"""

import numpy as np

class PoseValidator:
    """
    Validates MediaPipe pose landmarks for reliability.
    Checks visibility, completeness, and physical plausibility.
    """
    
    # Minimum visibility threshold (0-1 scale)
    # Lower values = more sensitive, 0.5 = medium, 0.7+ = strict
    VISIBILITY_THRESHOLD = 0.5
    
    # Required landmarks for each exercise
    REQUIRED_LANDMARKS = {
        "Bicep Curls": {
            "right": [11, 12, 13, 14, 15, 16],  # Right shoulder, elbow, wrist
            "left": [11, 13, 15],  # Left shoulder, elbow, wrist
        },
        "Hamstring Curls": {
            "right": [23, 24, 25, 26, 27, 28],  # Right hip, knee, ankle
            "left": [23, 25, 27],  # Left hip, knee, ankle
        },
        "Lateral Raises": {
            "right": [11, 12, 13, 14, 15, 16],  # Shoulders, elbows, wrists
            "left": [11, 13, 15],
        },
        "Straight Leg Raise": {
            "right": [23, 24, 25, 26, 27, 28],  # Right hip, knee, ankle
            "left": [23, 25, 27],
        },
    }
    
    @staticmethod
    def is_pose_valid(landmarks, exercise_name, side, frame_shape, visibility_threshold=VISIBILITY_THRESHOLD):
        """
        Validate if detected pose is reliable for processing.
        
        Args:
            landmarks: MediaPipe landmarks from pose.process()
            exercise_name: Name of the exercise (e.g., "Bicep Curls")
            side: Detected side "left" or "right"
            frame_shape: Shape of the frame (height, width, channels)
            visibility_threshold: Minimum visibility required (0-1)
        
        Returns:
            bool: True if pose is valid and should be processed
        """
        if landmarks is None:
            return False
        
        # Check 1: All required landmarks are visible
        if not PoseValidator._check_visibility(landmarks, exercise_name, side, visibility_threshold):
            return False
        
        # Check 2: All required landmarks are within frame bounds
        if not PoseValidator._check_frame_bounds(landmarks, exercise_name, side, frame_shape):
            return False
        
        # Check 3: Detected joints have reasonable distances (not distorted/glitchy)
        if not PoseValidator._check_physical_plausibility(landmarks, exercise_name, side):
            return False
        
        return True
    
    @staticmethod
    def _check_visibility(landmarks, exercise_name, side, threshold):
        """
        Check if all required landmarks have sufficient visibility.
        
        Returns:
            bool: True if all required landmarks are visible above threshold
        """
        if exercise_name not in PoseValidator.REQUIRED_LANDMARKS:
            return True  # If exercise not in config, assume valid
        
        required = PoseValidator.REQUIRED_LANDMARKS[exercise_name].get(side, [])
        
        for landmark_idx in required:
            if landmark_idx >= len(landmarks):
                return False
            
            landmark = landmarks[landmark_idx]
            if landmark.visibility < threshold:
                return False
        
        return True
    
    @staticmethod
    def _check_frame_bounds(landmarks, exercise_name, side, frame_shape):
        """
        Check if all required landmarks are within frame bounds.
        Prevents processing when body extends beyond frame edges.
        
        Returns:
            bool: True if all landmarks are within bounds
        """
        height, width = frame_shape[:2]
        
        if exercise_name not in PoseValidator.REQUIRED_LANDMARKS:
            return True
        
        required = PoseValidator.REQUIRED_LANDMARKS[exercise_name].get(side, [])
        
        for landmark_idx in required:
            if landmark_idx >= len(landmarks):
                return False
            
            landmark = landmarks[landmark_idx]
            x = landmark.x * width
            y = landmark.y * height
            
            # Check if landmark is within frame with some margin
            margin = 20  # pixels from edge
            if x < margin or x > width - margin or y < margin or y > height - margin:
                return False
        
        return True
    
    @staticmethod
    def _check_physical_plausibility(landmarks, exercise_name, side):
        """
        Check if detected landmarks have reasonable distances between them.
        Detects glitches where MediaPipe places joints in impossible positions.
        
        Returns:
            bool: True if landmark distances seem physically plausible
        """
        # Define max distance ratios for body parts
        # Example: shoulder to wrist should be ~2x shoulder to elbow
        max_ratios = {
            "shoulder_to_wrist": 0.8,  # ratio to shoulder-elbow distance
            "hip_to_ankle": 0.8,
        }
        
        try:
            if "Bicep" in exercise_name or "Lateral" in exercise_name:
                # Check arm proportions
                if side == "right":
                    shoulder = landmarks[12]
                    elbow = landmarks[14]
                    wrist = landmarks[16]
                else:
                    shoulder = landmarks[11]
                    elbow = landmarks[13]
                    wrist = landmarks[15]
                
                # Calculate distances
                shoulder_to_elbow = np.sqrt(
                    (elbow.x - shoulder.x)**2 + (elbow.y - shoulder.y)**2
                )
                shoulder_to_wrist = np.sqrt(
                    (wrist.x - shoulder.x)**2 + (wrist.y - shoulder.y)**2
                )
                
                # Should-to-wrist distance should be > elbow distance (arm is bent/extended)
                # But not unreasonably far
                if shoulder_to_elbow == 0:
                    return False
                
                ratio = shoulder_to_wrist / shoulder_to_elbow
                if ratio < 0.5 or ratio > 2.5:  # Unrealistic arm proportions
                    return False
            
            elif "Leg" in exercise_name or "Hamstring" in exercise_name:
                # Check leg proportions
                if side == "right":
                    hip = landmarks[24]
                    knee = landmarks[26]
                    ankle = landmarks[28]
                else:
                    hip = landmarks[23]
                    knee = landmarks[25]
                    ankle = landmarks[27]
                
                # Calculate distances
                hip_to_knee = np.sqrt(
                    (knee.x - hip.x)**2 + (knee.y - hip.y)**2
                )
                hip_to_ankle = np.sqrt(
                    (ankle.x - hip.x)**2 + (ankle.y - hip.y)**2
                )
                
                if hip_to_knee == 0:
                    return False
                
                ratio = hip_to_ankle / hip_to_knee
                if ratio < 0.8 or ratio > 2.5:  # Unrealistic leg proportions
                    return False
        
        except (AttributeError, IndexError):
            return False
        
        return True
    
    @staticmethod
    def get_confidence_score(landmarks, exercise_name, side):
        """
        Calculate overall confidence score (0-1) for the detected pose.
        Useful for logging which frames were high/low confidence.
        
        Returns:
            float: Average visibility of required landmarks
        """
        if exercise_name not in PoseValidator.REQUIRED_LANDMARKS:
            return 0.0
        
        required = PoseValidator.REQUIRED_LANDMARKS[exercise_name].get(side, [])
        if not required:
            return 0.0
        
        visibilities = [landmarks[idx].visibility for idx in required if idx < len(landmarks)]
        
        if not visibilities:
            return 0.0
        
        return np.mean(visibilities)
