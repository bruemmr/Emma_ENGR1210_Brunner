try:
    import hal_pico as hw
except ImportError:
    import hal_pc as hw

# The lines above allow this program to run on either a Raspberry Pi Pico (with the hal_pico.py module) 
# or on a PC (with the hal_pc.py module). The hal_pc.py module simulates the hardware for testing.

import morse_code
# The morse_code.py module contains the Morse code encoding and decoding logic, as well as timing constants.

from morse_code import WORD_GAP_MS, DOT_MS, DASH_MS, SYMBOL_GAP_MS, LETTER_GAP_MS, encode_message
# The constants above are used for timing the Morse code signals.

def press(key, prompt):
    # Wait until the student types the given key (L or D) and presses Enter.
    while input(prompt).strip().lower() != key:
        print("   (type", key.upper(), "then Enter)")
# The def press function is a helper function that waits for the user to press a specific key and then Enter. 
# It is used during calibration to synchronize actions between two boards.

def blink_pattern(pattern):
    # pattern is one letter, like '.-'
    for index, symbol in enumerate(pattern):
        # for index, symbol in enumerate(pattern): loops through each symbol in the Morse code pattern (dot or dash) and blinks the LED accordingly. 
        # Enumerate gives both the index and the symbol, which is useful for determining if we need to add a gap after the symbol.

        if symbol == '.':
            on_ms = DOT_MS
        elif symbol == '-':
            on_ms = DASH_MS
        elif symbol == ' ':
            hw.set_led_timed(False, WORD_GAP_MS)
            continue
        else:
            continue
        # == The if-elif-else block above determines the duration to keep the LED on based on whether the symbol is a dot (.) or a dash (-).
        #     
        hw.set_led_timed(True, on_ms)
        # hw.set_led_timed(True, on_ms) turns the LED on for the calculated duration (on_ms). 
        # The set_led_timed function handles turning the LED on and then off after the specified time.

        if index < len(pattern) - 1:
            hw.set_led_timed(False, SYMBOL_GAP_MS)
        # The if index < len(pattern) - 1: block adds a gap between symbols (dots and dashes) in the same letter, except after the last symbol.

    print("...done")

# The blink_pattern function takes a Morse code pattern (like '.-') and blinks the LED accordingly.

def send_message(message):
    morse_patterns = encode_message(message)
        # The encode_message function from the morse_code module converts the text message into a list of Morse code patterns, 
        # where each pattern corresponds to a letter or space in the message.

    print("Morse code:", morse_patterns)

    for pattern in morse_patterns:
        blink_pattern(pattern)
        hw.set_led_timed(False, LETTER_GAP_MS)
        # After blinking each letter's Morse code pattern, the program waits for a letter gap duration before proceeding to the next letter.

    hw.set_led(False)
        # After sending the entire message, the LED is turned off to ensure it is not left on.

# The send_message function takes a text message, encodes it into Morse code patterns, and then blinks the LED for each pattern.

def calibrate():

    samples = 20
    settle_ms = 300
    pause_ms = 10

    
    hw.set_led(False)
        # The hw.set_led(False) line ensures that the LED is turned off before starting the calibration process.

    print("1. On the OTHER board → turn its LED ON (bright).")
    press("1", "    When the other LED is ON, type L then Enter: ")
        # The press is a function that waits for the user to type "L" and press Enter, indicating that the other board's LED is on. 
        # So it does require something to be identified as the press signal, which is "L" in this case.

    hw.sleep_ms(settle_ms)
        # The hw.sleep_ms(settle_ms) line introduces a delay to allow the light sensor to stabilize after the other board's LED is turned on.

    lit_total = 0
    for i in range(samples):
        reading = hw.read_u16()
        lit_total = lit_total + reading
        hw.sleep_ms(pause_ms)
    lit_avg = lit_total / samples
        # The for loop above takes multiple readings from the light sensor while the other board's LED is on, sums them up, and calculates the average reading (lit_avg).

    print(f"   Lit average  : {lit_avg:.1f}")
        # the {lit_avg:.1f} formats the average reading to one decimal place for display.

    print("\n2. On the OTHER board → turn its LED OFF (dark).")
    press("d", "   When the other LED is OFF, type D then Enter: ")
        # The press function is called again to wait for the user to indicate that the other board's LED is off by typing "D" and pressing Enter.

    hw.sleep_ms(settle_ms)
        # The hw.sleep_ms(settle_ms) line introduces another delay to allow the light sensor to stabilize after the other board's LED is turned off.

    dark_total = 0
    for i in range(samples):
        reading = hw.read_u16()
        dark_total = dark_total + reading
        hw.sleep_ms(pause_ms)
    dark_avg = dark_total / samples
        # The for loop above takes multiple readings from the light sensor while the other board's LED is off, sums them up, and calculates the average reading (dark_avg).
    
    print(f"   Dark average : {dark_avg:.1f}")
        # The {dark_avg:.1f} formats the average reading to one decimal place for display.

    midpoint = (dark_avg + lit_avg) / 2
    hw.set_threshold(int(midpoint))
    print(f"   Threshold    : {int(midpoint)}")
        # The midpoint is calculated as the average of the dark and lit averages, and it is set as the threshold for detecting light. 
        # The threshold value is first converted to an integer and then printed for reference.

    dark_max_dev = 0
    for i in range(samples):
        reading = hw.read_u16()
        deviation = abs(reading - dark_avg)
            # abs(reading - dark_avg) calculates the absolute deviation of the current reading from the dark average. 
            # abs() ensures that the deviation is always a positive value, regardless of whether the reading is above or below the dark average.

        if deviation > dark_max_dev:
            dark_max_dev = deviation
        hw.sleep_ms(pause_ms)
        # The for loop above measures the maximum deviation of the light sensor readings from the dark average.

    print("\n3. On the OTHER board → turn its LED ON again (noise check).")
    press("l", "    When the other LED is ON, type L then Enter: ")
    hw.sleep_ms(settle_ms)
        # The press function is called again to wait for the user to indicate that the other board's LED is on by typing "L" and pressing Enter.

    lit_max_dev = 0
    for i in range(samples):
        reading = hw.read_u16()
        deviation = abs(reading - lit_avg)
        if deviation > lit_max_dev:
            lit_max_dev = deviation
        hw.sleep_ms(pause_ms)
        # The for loop above measures the maximum deviation of the light sensor readings from the lit average.

    noise = dark_max_dev
    if lit_max_dev > noise:
        noise = lit_max_dev
        # The noise variable is set to the maximum of the dark and lit maximum deviations, representing the overall noise level in the light sensor readings.

    margin = noise * 1.5
    if margin < 30:          # safety floor for real ambient light
        margin = 30
        # The margin is calculated as 1.5 times the noise level, but it is ensured to be at least 30 to account for real ambient light conditions.

    low  = midpoint - margin
    high = midpoint + margin
        # The low and high values define the band for reliable light detection, calculated by subtracting and adding the margin from/to the midpoint.

    hw.set_band(int(low), int(high))
        # The hw.set_band(int(low), int(high)) line sets the detection band for the light sensor, allowing it to reliably detect light within the specified range.

    print(f"   Max noise    : {noise:.1f}")
    print(f"   Band         : {int(low)} to {int(high)}")
        # The max noise and band values are printed for reference, showing the maximum noise level and the range for reliable light detection.

    
    hw.set_led(False)
        # The hw.set_led(False) line ensures that the LED is turned off after the calibration process is complete.

    print("Calibration finished.\n")

# def calibrate function measures the light sensor readings when the other board's LED is ON and OFF, calculates the average readings, 
# sets a threshold for detecting light, and establishes a noise margin to create a band for reliable detection.

def receive():
    decoded_message = ""
    current_pattern = ""
        # = "" initializes an empty string to hold the current Morse code pattern being received.

    on_count = 0
    off_count = 0
    previous_light = False
        # The on_count and off_count variables are used to count the number of consecutive samples where the light is detected as ON or OFF, respectively.

    dot_reads = int(morse_code.DOT_MS / morse_code.SAMPLE_MS)
        # dot_reads calculates the number of samples that correspond to the duration of a dot in Morse code, based on the defined DOT_MS and SAMPLE_MS constants.
        # Realistic sensor (ramp + hysteresis) makes measured gaps a few samples shorter, so we use slightly lower decision thresholds.
    
    letter_gap_reads = int(dot_reads * 2.5)   # was *3
    word_gap_reads   = int(dot_reads * 5)     # was *7
    end_reads = dot_reads * 14
        # The letter_gap_reads, word_gap_reads, and end_reads variables define the number of samples that correspond to the gaps between letters, words, 
        # and the end of a message, respectively.

    print("  Listening... (long dark ends the message)")

    while True:
        light_on = hw.is_lit()
        # The light_on variable is set to True if the light sensor detects light (the other board's LED is on) and False otherwise.

        if light_on:
            if not previous_light:
                if off_count > 0:
                    if off_count >= word_gap_reads:
                        if current_pattern != "":
                            decoded_message = decoded_message + morse_code.decode_pattern(current_pattern)
                            current_pattern = ""

                        if decoded_message != "" and decoded_message[-1] != " ":
                            decoded_message = decoded_message + " "

                    elif off_count >= letter_gap_reads:
                        if current_pattern != "":
                            decoded_message = decoded_message + morse_code.decode_pattern(current_pattern)
                            current_pattern = ""
                off_count = 0
            on_count = on_count + 1
            # The if light_on: block handles the case when the light sensor detects light. It checks if the previous state was dark and processes 
            # the off_count to determine if a letter or word gap has occurred. It then increments the on_count for the current light detection.

        else:
            if previous_light:
                if on_count < dot_reads * 2:
                    current_pattern = current_pattern + "."
                else:
                    current_pattern = current_pattern + "-"
                on_count = 0

            off_count = off_count + 1

            if off_count >= end_reads:
                break
            # The else block handles the case when the light sensor does not detect light. It checks if the previous state was light and processes 
            # the on_count to determine if a dot or dash has been detected. It then increments the off_count and checks if the end of the message has been reached.

        previous_light = light_on
        hw.sleep_ms(morse_code.SAMPLE_MS)
            # The two lines above update the previous_light state and introduce a delay for the next sample, based on the defined SAMPLE_MS constant.

    if current_pattern != "":
        decoded_message = decoded_message + morse_code.decode_pattern(current_pattern)
        # The if current_pattern != "": block checks if there is any remaining Morse code pattern after the loop ends and decodes it into a character,
        # appending it to the decoded_message.

    return decoded_message

# def recieve function listens for Morse code signals from the light sensor, decodes the received patterns into characters, and constructs the final decoded message.

def led_ON_OFF():
    print("\n=== LED ON and OFF (for the other board's calibration) ===")
    print("This board's LED is under your control.")
    print("The other person will tell you when to turn it on or off.\n")

    hw.set_led(False)
        # The hw.set_led(False) line ensures that the LED is turned off before entering the manual control loop.

    while True:
        cmd = input("  [o]n   [f]off   (blank = back to menu): ").strip().lower()
        if cmd == "":
            hw.set_led(False)
            break
        elif cmd in ("o", "on"):
            hw.set_led(True)
            print("  LED is ON")
        elif cmd in ("f", "off"):
            hw.set_led(False)
            print("  LED is OFF")
        else:
            print("  type o, f, or just Enter")

# def led_ON_OFF function allows the user to manually control the LED on their board, which is useful for assisting the other board's calibration process.

# THE MORSE CODE STATION
print("Board:", hw.board_info())
print("Morse station - same program on both boards.")
    # The print statements above display information about the board and indicate that the Morse code station program is running on both boards. 

while True:

    mode = input("\n[c]alibrate  [s]end  [r]eceive  [l]ed_ON_OFF  (blank to quit): ")
    mode = mode.strip().lower()

    if mode == "":
        break

    elif mode == "c" or mode == "calibrate":
        # Measures the OTHER board only (uses press L / press D)
        calibrate()

    elif mode == "s" or mode == "send":
        message = input("  message to SEND: ")
        message = message.strip().upper()

        if message != "":
            send_message(message)

    elif mode == "r" or mode == "receive":
        # Receiver must keep its own LED OFF
        hw.set_led(False)
        decoded = receive()
        print("  you received:", decoded)

    elif mode == "l" or mode == "led" or mode == "led_ON_OFF":
        # Helper so the other person can turn this LED on/off during their calibrate
        led_ON_OFF()

    else:
        print("  please type c, s, r, or l")
        
    # the while loop above continuously prompts the user to select a mode of operation (calibrate, send, receive, or LED control) 
    # and executes the corresponding function based on the user's input.
print("done.")