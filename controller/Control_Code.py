import pygame
import socket
import time
# Network setup
PI_IP = "10.0.0.9"  # Replace with your Pi's IP DO NOT COMMIT THIS CHANGE
PI_PORT = 5005
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
# Joystick setup
pygame.init()
pygame.joystick.init()
joystick = pygame.joystick.Joystick(0)
joystick.init()
def format_pwm(val):
    return max(1100, min(1900, int(val)))
def apply_deadzone(val, threshold=0.1):
    return 0 if abs(val) < threshold else val
def smooth_pwm(current, target, step=20):
    if abs(target - current) <= step:
        return target
    elif target > current:
        return current + step
    else:
        return current - step
# Initialize
current_pwm = [1500] * 8
claw_pwm = 1500
turn_pwm = 500
scale = 200
b_prev = 0
print("Controls:")
print("LB          = open claw")
print("RB          = close claw")
print("LT          = down")
print("RT          = up")
print("Left stick  = forward/back/strafe")
print("Right stick = rotate ROV")
print("D-pad L/R   = rotate claw")
print("B button    = toggle speed")
try:
    while True:
        pygame.event.pump()
        # LB and RB for claw — instant response, no ramp
        lb = joystick.get_button(9)
        rb = joystick.get_button(10)
        if lb and not rb:
            claw_pwm = 1000        # open instantly
        elif rb and not lb:
            claw_pwm = 2000        # close instantly
        else:
            claw_pwm = 1500        # stop immediately on release
        
        # D-pad for rotation (buttons 11-14 on Xbox Bluetooth Mac)
        dpad_left  = joystick.get_button(13)
        dpad_right = joystick.get_button(14)
        if dpad_left and not dpad_right:
            turn_pwm = 500
        elif dpad_right and not dpad_left:
            turn_pwm = 2500
        else:
            turn_pwm = 1500
        # Left stick for movement
        f = apply_deadzone(-joystick.get_axis(1))  # forward/back
        s = apply_deadzone(joystick.get_axis(0))   # strafe left/right
        r = apply_deadzone(joystick.get_axis(2))   # right stick rotate
        
        # LT and RT for vertical (axes 4 and 5)
        lt_val = joystick.get_axis(4)   # down
        rt_val = joystick.get_axis(5)   # up
        z_raw = rt_val - lt_val
        z = 0 if abs(z_raw) < 0.1 else z_raw
        z = max(-1, min(1, z))


       # B button scale toggle
        b_button = joystick.get_button(1)
        if b_button == 1 and b_prev == 0:
            if scale == 200:
                scale = 50
            else:
                scale = 200
            print("B pressed! Scale is now", scale)
        b_prev = b_button
    
        # Motor mixing
        target_pwm0 = format_pwm(1500 + scale * (+f + s + r))  # motor6
        target_pwm1 = format_pwm(1500 + scale * (-f - s - r))  # motor1
        target_pwm4 = format_pwm(1500 + scale * (+f - s - r))  # motor0
        target_pwm6 = format_pwm(1500 + scale * (+f - s + r))  # motor4
        
        vertical_pwm         = format_pwm(1500 + scale * z)
        vertical_pwm_flipped = format_pwm(1500 - scale * z)
        
        target_pwm2 = vertical_pwm_flipped
        target_pwm3 = vertical_pwm_flipped
        target_pwm5 = vertical_pwm_flipped
        target_pwm7 = vertical_pwm
        
        target_list = [target_pwm0, target_pwm1, target_pwm2, target_pwm3,
                       target_pwm4, target_pwm5, target_pwm6, target_pwm7]
        for i in range(8):
            current_pwm[i] = smooth_pwm(current_pwm[i], target_list[i], step=20)
        
        # Send everything
        msg = ",".join(str(p) for p in current_pwm + [claw_pwm, turn_pwm])
        sock.sendto(msg.encode(), (PI_IP, PI_PORT))
        print("PWM:", current_pwm, "| Claw:", claw_pwm, "| Turn:", turn_pwm)
        time.sleep(0.01)
                
except KeyboardInterrupt:
    sock.sendto(",".join(["1500"] * 10).encode(), (PI_IP, PI_PORT))
    sock.close()
    print("Stopped.") 
        
    




