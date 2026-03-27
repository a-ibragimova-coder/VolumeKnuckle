import cv2
import mediapipe as mp
import numpy as np
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL, CoInitialize
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

# Initialize COM
CoInitialize()

# Initialize volume control
devices = AudioUtilities.GetSpeakers()
volume = devices.EndpointVolume

# Initialize MediaPipe Hands
mpHands = mp.solutions.hands
hands = mpHands.Hands(static_image_mode=False, max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.7)
mpDraw = mp.solutions.drawing_utils

# Function to check if hand is a closed fist (improved version)
def is_fist(lmList, hand_label):
    # Get key points
    # For thumb: check if thumb tip (4) is close to index finger MCP (5) or palm
    thumb_tip = lmList[4]
    index_mcp = lmList[5]
    
    # Calculate distance between thumb tip and index MCP
    thumb_index_dist = np.sqrt((thumb_tip[1] - index_mcp[1])**2 + (thumb_tip[2] - index_mcp[2])**2)
    
    # Check if all fingers are curled (tips below their PIP joints)
    fingers_curled = True
    for tip, pip in [(8,6), (12,10), (16,14), (20,18)]:
        # For a curled finger, the tip should be above (lower y value) or close to the PIP
        # Actually, when fist is closed, finger tips are below (higher y value) the PIPs
        if lmList[tip][2] < lmList[pip][2] - 30:  # Allow some tolerance
            fingers_curled = False
    
    # For a fist, thumb should be tucked in (close to index finger)
    thumb_tucked = thumb_index_dist < 60  # Adjust threshold as needed
    
    # For fist detection: all fingers curled AND thumb tucked in
    return fingers_curled and thumb_tucked

# Capture video
cap = cv2.VideoCapture(0)

# Dead zone settings
dead_zone_percent = 10  # 10% dead zone at top and bottom
fist_detected = False
fist_position_y = 0

while True:
    success, img = cap.read()
    if not success:
        break

    imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(imgRGB)
    
    h, w, c = img.shape
    
    # Calculate dead zone boundaries
    dead_zone_top = int(h * (dead_zone_percent / 100))
    dead_zone_bottom = int(h * ((100 - dead_zone_percent) / 100))
    
    # Visualize dead zones
    # Top dead zone (red)
    cv2.rectangle(img, (0, 0), (w, dead_zone_top), (0, 0, 255), -1)
    cv2.putText(img, "DEAD ZONE", (w//2 - 50, dead_zone_top//2), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    # Bottom dead zone (red)
    cv2.rectangle(img, (0, dead_zone_bottom), (w, h), (0, 0, 255), -1)
    cv2.putText(img, "DEAD ZONE", (w//2 - 50, dead_zone_bottom + 30), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    # Active zone (semi-transparent green overlay)
    overlay = img.copy()
    cv2.rectangle(overlay, (0, dead_zone_top), (w, dead_zone_bottom), (0, 255, 0), -1)
    cv2.addWeighted(overlay, 0.2, img, 0.8, 0, img)
    
    # Draw zone boundary lines
    cv2.line(img, (0, dead_zone_top), (w, dead_zone_top), (255, 255, 255), 2)
    cv2.line(img, (0, dead_zone_bottom), (w, dead_zone_bottom), (255, 255, 255), 2)
    
    if results.multi_hand_landmarks:
        for i, handLms in enumerate(results.multi_hand_landmarks):
            hand_label = results.multi_handedness[i].classification[0].label
            lmList = []
            for id, lm in enumerate(handLms.landmark):
                cx, cy = int(lm.x * w), int(lm.y * h)
                lmList.append([id, cx, cy])
            
            # Check if hand is in fist position
            if is_fist(lmList, hand_label):
                fist_detected = True
                # Get vertical position (use wrist or palm center)
                # Using wrist (landmark 0) for more stable tracking
                fist_position_y = lmList[0][2]  # y-coordinate of wrist
                
                # Map fist height to volume percentage
                # Only adjust if outside dead zones
                if fist_position_y < dead_zone_top:
                    # In top dead zone - set to 100% volume
                    volume.SetMasterVolumeLevelScalar(1.0, None)
                    cv2.putText(img, "MAX VOLUME", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 
                                0.7, (0, 255, 0), 2)
                elif fist_position_y > dead_zone_bottom:
                    # In bottom dead zone - set to 0% volume
                    volume.SetMasterVolumeLevelScalar(0.0, None)
                    cv2.putText(img, "MIN VOLUME", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 
                                0.7, (0, 0, 255), 2)
                else:
                    # In active zone - map position to volume percentage
                    # Higher position (lower y) = higher volume
                    active_range = dead_zone_bottom - dead_zone_top
                    position_in_active = dead_zone_bottom - fist_position_y
                    percentage = (position_in_active / active_range) * 100
                    percentage = max(0, min(100, percentage))  # Clamp to 0-100
                    volume.SetMasterVolumeLevelScalar(percentage / 100, None)
                
                # Draw fist indicator with position
                cv2.circle(img, (lmList[0][1], lmList[0][2]), 20, (0, 255, 0), -1)
                cv2.putText(img, "FIST", (lmList[0][1] - 20, lmList[0][2] - 20), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                # Draw volume indicator bar at fist position
                vol_percent = volume.GetMasterVolumeLevelScalar() * 100
                bar_height = int((vol_percent / 100) * (dead_zone_bottom - dead_zone_top))
                cv2.rectangle(img, (w - 50, dead_zone_bottom - bar_height), 
                            (w - 30, dead_zone_bottom), (0, 255, 0), -1)
                
            else:
                fist_detected = False
                # Show hand status
                cv2.putText(img, "OPEN HAND", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 
                           0.7, (0, 0, 255), 2)
            
            # Draw hand landmarks
            mpDraw.draw_landmarks(img, handLms, mpHands.HAND_CONNECTIONS)
    
    # Display current volume level with visual indicator
    current_vol_scalar = volume.GetMasterVolumeLevelScalar()
    current_vol_percent = int(current_vol_scalar * 100)
    
    # Draw volume bar
    bar_height = int((current_vol_percent / 100) * (dead_zone_bottom - dead_zone_top))
    cv2.rectangle(img, (w - 50, dead_zone_bottom - bar_height), 
                 (w - 30, dead_zone_bottom), (0, 255, 0), -1)
    cv2.rectangle(img, (w - 50, dead_zone_top), (w - 30, dead_zone_bottom), (255, 255, 255), 2)
    
    # Display volume percentage
    cv2.putText(img, f"Volume: {current_vol_percent}%", (10, 30), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    # Display fist detection status
    if fist_detected:
        cv2.putText(img, "FIST DETECTED - Adjusting Volume", (10, 70), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    else:
        cv2.putText(img, "Make a FIST to control volume", (10, 70), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    
    # Display hand position in active zone
    if fist_detected and dead_zone_top < fist_position_y < dead_zone_bottom:
        position_percent = ((dead_zone_bottom - fist_position_y) / (dead_zone_bottom - dead_zone_top)) * 100
        cv2.putText(img, f"Position: {int(position_percent)}%", (10, 130), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    cv2.imshow("Volume Control with Fist", img)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()