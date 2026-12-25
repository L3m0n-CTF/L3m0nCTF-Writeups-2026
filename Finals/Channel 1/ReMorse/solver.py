import cv2
import numpy as np
import matplotlib.pyplot as plt

# ==========================================
# CONFIGURATION
# ==========================================
VIDEO_FILENAME = "ReMorse.mp4"
MORSE_DICT = {
    'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.',
    'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..',
    'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-', 'R': '.-.',
    'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
    'Y': '-.--', 'Z': '--..', '1': '.----', '2': '..---', '3': '...--',
    '4': '....-', '5': '.....', '6': '-....', '7': '--...', '8': '---..',
    '9': '----.', '0': '-----'
}
REV_MORSE_DICT = {v: k for k, v in MORSE_DICT.items()}

def extract_brightness(video_path):
    """Extracts the average brightness of the left border of each frame."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[!] Error opening video file: {video_path}")
        return None

    brightness_values = []
    print("[+] Extracting frame brightness data from the video border...")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        
        # Sample only the left 5% of the frame (the pillarbox border)
        # We also crop slightly from the top and bottom to avoid edge artifacts
        left_border = gray[int(h*0.1):int(h*0.9), :int(w*0.05)]
        
        mean_val = np.mean(left_border)
        brightness_values.append(mean_val)

    cap.release()
    return np.array(brightness_values)

def solve():
    # 1. Get luminance data from the border
    brightness = extract_brightness(VIDEO_FILENAME)
    if brightness is None: return

    # 2. Dynamic threshold calculation
    threshold = (np.median(brightness) + np.max(brightness)) / 2.0
    print(f"[+] Calculated dynamic brightness threshold: {threshold:.2f}")

    binary_signal = (brightness > threshold).astype(int)

    # 3. Run-Length Encoding
    runs = []
    current_val = binary_signal[0]
    count = 0
    for val in binary_signal:
        if val == current_val:
            count += 1
        else:
            runs.append((current_val, count))
            current_val = val
            count = 1
    runs.append((current_val, count))

    # 4. Decode Morse Code based on frame counts (30 FPS)
    decoded_string = ""
    current_symbol = ""

    print("[+] Decoding frames based on timing...")
    for state, length in runs:
        if state == 1:  # Flash ON
            if 1 <= length <= 5:       # Expected: 3 frames (Dot)
                current_symbol += "."
            elif 6 <= length <= 13:    # Expected: 9 frames (Dash)
                current_symbol += "-"
        
        elif state == 0:  # Flash OFF
            if length > 5:             # Expected: >9 frames (Inter-letter gap)
                if current_symbol:
                    char = REV_MORSE_DICT.get(current_symbol, '?')
                    decoded_string += char
                    current_symbol = ""

    if current_symbol:
        decoded_string += REV_MORSE_DICT.get(current_symbol, '?')

    print("\n===========================================")
    print(f"FLAG RECOVERED: {decoded_string}")
    print("===========================================\n")

    # 5. Plot the data for visual verification
    plt.figure(figsize=(12, 4))
    plt.plot(brightness, label='Border Brightness')
    plt.axhline(y=threshold, color='r', linestyle='--', label='Calculated Threshold')
    plt.title('Video Left Border Brightness over Time')
    plt.xlabel('Frame Number')
    plt.ylabel('Average Brightness (Left 5%)')
    plt.legend()
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    solve()