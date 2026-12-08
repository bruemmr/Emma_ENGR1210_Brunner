try:
    import hal_pico as hw
except ImportError:
    import hal_pc as hw

import morse_code

from morse_code import WORD_GAP_MS, DOT_MS, DASH_MS, SYMBOL_GAP_MS, LETTER_GAP_MS, encode_message


def press(key, prompt):
    # Wait until the student types the given key (L or D) and presses Enter.
    while input(prompt).strip().lower() != key:
        print("   (type", key.upper(), "then Enter)")

def blink_pattern(pattern):
    # pattern is one letter, like '.-'
    for index, symbol in enumerate(pattern):
        if symbol == '.':
            on_ms = DOT_MS
        elif symbol == '-':
            on_ms = DASH_MS
        elif symbol == ' ':
            hw.set_led_timed(False, WORD_GAP_MS)
            continue
        else:
            continue

        hw.set_led_timed(True, on_ms)

        if index < len(pattern) - 1:
            hw.set_led_timed(False, SYMBOL_GAP_MS)

    print("...done")


def send_message(message):
    morse_patterns = encode_message(message)

    print("Morse code:", morse_patterns)

    for pattern in morse_patterns:
        blink_pattern(pattern)
        hw.set_led_timed(False, LETTER_GAP_MS)

    # Always leave our LED off when finished sending
    hw.set_led(False)


def calibrate():

    samples = 20
    settle_ms = 300
    pause_ms = 10

    # Force our own LED off so we do not shine on ourselves
    hw.set_led(False)


    print("1. On the OTHER board → turn its LED ON (bright).")
    press("1", "    When the other LED is ON, type L then Enter: ")

    hw.sleep_ms(settle_ms)

    lit_total = 0
    for i in range(samples):
        reading = hw.read_u16()
        lit_total = lit_total + reading
        hw.sleep_ms(pause_ms)
    lit_avg = lit_total / samples

    print(f"   Lit average  : {lit_avg:.1f}")

    print("\n2. On the OTHER board → turn its LED OFF (dark).")
    press("d", "   When the other LED is OFF, type D then Enter: ")

    hw.sleep_ms(settle_ms)

    dark_total = 0
    for i in range(samples):
        reading = hw.read_u16()
        dark_total = dark_total + reading
        hw.sleep_ms(pause_ms)
    dark_avg = dark_total / samples

    print(f"   Dark average : {dark_avg:.1f}")

    midpoint = (dark_avg + lit_avg) / 2
    hw.set_threshold(int(midpoint))
    print(f"   Threshold    : {int(midpoint)}")

    dark_max_dev = 0
    for i in range(samples):
        reading = hw.read_u16()
        deviation = abs(reading - dark_avg)
        if deviation > dark_max_dev:
            dark_max_dev = deviation
        hw.sleep_ms(pause_ms)

    print("\n3. On the OTHER board → turn its LED ON again (noise check).")
    press("l", "    When the other LED is ON, type L then Enter: ")
    hw.sleep_ms(settle_ms)

    lit_max_dev = 0
    for i in range(samples):
        reading = hw.read_u16()
        deviation = abs(reading - lit_avg)
        if deviation > lit_max_dev:
            lit_max_dev = deviation
        hw.sleep_ms(pause_ms)

    noise = dark_max_dev
    if lit_max_dev > noise:
        noise = lit_max_dev

    margin = noise * 1.5
    if margin < 30:          # safety floor for real ambient light
        margin = 30

    low  = midpoint - margin
    high = midpoint + margin

    hw.set_band(int(low), int(high))

    print(f"   Max noise    : {noise:.1f}")
    print(f"   Band         : {int(low)} to {int(high)}")

    # Leave our LED off
    hw.set_led(False)
    print("Calibration finished.\n")

def receive():
    decoded_message = ""
    current_pattern = ""

    on_count = 0
    off_count = 0
    previous_light = False

    dot_reads = int(morse_code.DOT_MS / morse_code.SAMPLE_MS)

    # Realistic sensor (ramp + hysteresis) makes measured gaps a few samples
    # shorter, so we use slightly lower decision thresholds.
    letter_gap_reads = int(dot_reads * 2.5)   # was *3
    word_gap_reads   = int(dot_reads * 5)     # was *7
    end_reads = dot_reads * 14

    print("  Listening... (long dark ends the message)")

    while True:
        light_on = hw.is_lit()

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

        previous_light = light_on
        hw.sleep_ms(morse_code.SAMPLE_MS)

    if current_pattern != "":
        decoded_message = decoded_message + morse_code.decode_pattern(current_pattern)

    return decoded_message

def led_ON_OFF():
    print("\n=== LED ON and OFF (for the other board's calibration) ===")
    print("This board's LED is under your control.")
    print("The other person will tell you when to turn it on or off.\n")

    hw.set_led(False)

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



# THE MORSE CODE STATION

print("Board:", hw.board_info())
print("Morse station – same program on both boards.")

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

print("done.")