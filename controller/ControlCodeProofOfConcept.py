import pygame
import socket
import time
# Network setup
PI_IP = "rovtest.local"  # Replace with your Pi's IP DO NOT COMMIT THIS CHANGE - also we need to stop this from cycling at some point bcs otherwise a small glitch will exit all our code with errors which isn't good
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
current_pwm = [1500] * 6
scale = 200
b_prev = 0
print("Controls:")
print("LT          = down")
print("RT          = up")
print("Left stick  = forward/back/strafe")
print("Right stick = rotate ROV")
print("B button    = toggle speed")
try:
    while True:
        pygame.event.pump()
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
        # Thruster layout (top view, front is up):
        #       FL \     / FR     4 horizontal thrusters on the corners, each angled
        #           V1  V2        25 deg off the front-back axis, pointing outward
        #       RL /     \ RR     2 vertical thrusters: up/down by reversing spin
        target_fl = format_pwm(1500 + scale * (f - s + r))
        target_fr = format_pwm(1500 + scale * (f + s - r))
        target_rl = format_pwm(1500 + scale * (f + s + r))
        target_rr = format_pwm(1500 + scale * (f - s - r))

        vertical_pwm = format_pwm(1500 + scale * z)

        target_v1 = vertical_pwm
        target_v2 = vertical_pwm

        target_list = [target_fl, target_fr, target_rl,
                       target_rr, target_v1, target_v2]
        for i in range(6):
            current_pwm[i] = smooth_pwm(current_pwm[i], target_list[i], step=20)
        
        # Send everything
        msg = ",".join(str(p) for p in current_pwm)
        sock.sendto(msg.encode(), (PI_IP, PI_PORT))
        print("PWM:", current_pwm)
        time.sleep(0.01)
                
except KeyboardInterrupt:
    sock.sendto(",".join(["1500"] * 6).encode(), (PI_IP, PI_PORT))
    sock.close()
    print("Stopped.") 
        
    




