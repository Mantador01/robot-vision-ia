import socket
from time import sleep
from ev3dev2.motor import LargeMotor, MediumMotor, SpeedPercent, MoveTank
from ev3dev2.motor import OUTPUT_A, OUTPUT_B, OUTPUT_C, OUTPUT_D
from ev3dev2.sensor.lego import TouchSensor

right = LargeMotor(OUTPUT_A)
left = LargeMotor(OUTPUT_B)
claw = MediumMotor(OUTPUT_C)
# motor_d = LargeMotor(OUTPUT_D)

touch_sensor = TouchSensor()

# CLAW_DEGREES = 270

print("go motors")
print(claw.position)

class motorsME:
    def process_order(self, order : str) -> bool :
        print("run: ", order)
        if(order == "OPEN"):
            claw.on_to_position(100, 0)

        elif(order == "CLOSE"):
            claw.on_to_position(100, -270)
            return touch_sensor.is_pressed

        elif(order == "Up"):
            right.on(100)
            left.on(100)

        elif(order == "Right"):
            right.on(100)
            left.on(-100)

        elif(order == "Left"):
            right.on(-100)
            left.on(100)

        elif(order == "Down"):
            right.on(-100)
            left.on(-100)

        elif(order == "Stop"):
            right.off()
            left.off()

        # elif(order == "RACK_true"):
        #     motor_d.on(100)
        
        return True
        
# print("start")
# process_order("CLAW_CALIBRATE")
# print(claw.position)

# process_order("CLOSE")
# # process_order("RACK")
# # process_order("RACK_true")


# total = 7
# count = 0
# while True:
#     if touch_sensor.is_pressed:
#         count += 0.02
#         if count >= total:
#             break

# # motor_d.off()

# process_order("OPEN")

# process_order("FORWARD")
# process_order("FORWARD")


