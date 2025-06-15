import socket
from time import sleep
from ev3dev2.motor import LargeMotor, MediumMotor, SpeedPercent, MoveTank
from ev3dev2.motor import OUTPUT_A, OUTPUT_B, OUTPUT_C, OUTPUT_D
from ev3dev2.sensor.lego import TouchSensor
from ev3dev2.sensor import INPUT_1, INPUT_2

claw = MediumMotor(OUTPUT_B)
touch_sensor_2 = TouchSensor(INPUT_2)

claw.on_to_position(100, -250/2)
claw.reset()

while(touch_sensor_2.is_pressed):
    claw.on_for_degrees(100, 10)

claw.reset()