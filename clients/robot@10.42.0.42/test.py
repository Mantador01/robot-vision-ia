import socket
from time import sleep
from ev3dev2.motor import LargeMotor, MediumMotor, SpeedPercent, MoveTank
from ev3dev2.motor import OUTPUT_A, OUTPUT_B, OUTPUT_C, OUTPUT_D
from ev3dev2.sensor.lego import TouchSensor
from ev3dev2.sensor import INPUT_1, INPUT_2

right = LargeMotor(OUTPUT_A)
left = LargeMotor(OUTPUT_B)
rake1 = LargeMotor(OUTPUT_C)
rake2 = LargeMotor(OUTPUT_D)

touch_sensor1 = TouchSensor(INPUT_1)
touch_sensor2 = TouchSensor(INPUT_2)


rake1.on(25)
rake2.on(25)


while True:
    if touch_sensor1.is_pressed:
        print("1: ", touch_sensor1.is_pressed)
        rake1.off(100)
        rake2.off(100)
    elif (not touch_sensor1.is_pressed):
        rake1.on(25)
        rake2.on(25)
    if touch_sensor2.is_pressed:
        print("2 ", touch_sensor2.is_pressed)
        rake1.off(100)
        rake2.off(100)
        break;

rake1.off(100)
rake2.off(100)