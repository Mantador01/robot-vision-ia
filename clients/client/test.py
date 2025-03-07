import socket
from time import sleep
from ev3dev2.motor import LargeMotor, MediumMotor, SpeedPercent, MoveTank
from ev3dev2.motor import OUTPUT_A, OUTPUT_B, OUTPUT_C, OUTPUT_D
from ev3dev2.sensor.lego import TouchSensor

right = LargeMotor(OUTPUT_A)
left = LargeMotor(OUTPUT_B)
# claw = MediumMotor(OUTPUT_C)
# motor_d = LargeMotor(OUTPUT_D)


right.on(100)
left.on(100)

count = 0
total = 7

while True:
    print(count)
    count += 0.01
    if count >= total:
        break

right.off(100)
left.off(100)
