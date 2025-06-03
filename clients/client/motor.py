import socket
from time import sleep
from ev3dev2.motor import LargeMotor, MediumMotor, SpeedPercent, MoveTank
from ev3dev2.motor import OUTPUT_A, OUTPUT_B, OUTPUT_C, OUTPUT_D
from ev3dev2.sensor.lego import TouchSensor
from ev3dev2.sensor import INPUT_1, INPUT_2
from ev3dev2.sound import Sound

right = LargeMotor(OUTPUT_A)
left = LargeMotor(OUTPUT_B)
claw = MediumMotor(OUTPUT_C)
# motor_d = LargeMotor(OUTPUT_D)

touch_sensor_1 = TouchSensor(INPUT_1)
touch_sensor_2 = TouchSensor(INPUT_2)

# CLAW_DEGREES = 270

print("go motors")
print(claw.position)

speed = 100
turning_speed = 75

class motorsME:
    def fetch_sensor_information(self) -> bool:
        try:
            boolean = touch_sensor_1.is_pressed
            if(touch_sensor_2.is_pressed):
                sound = Sound()
                sound.speak("Hello, master!")
            return boolean
        except Exception as e:
            print("Erreur capteur :", e)
            return False

    def process_order(self, order : str) -> bool :
        print("run: ", order)
        if(order == "OPEN"):
            claw.on_to_position(100, 0)

        elif(order == "CLOSE"):
            claw.on_to_position(100, -250)
            return touch_sensor.is_pressed

        elif(order == "Up"):
            right.on(speed)
            left.on(speed)

        elif(order == "Right"):
            right.on(turning_speed)
            left.on(-turning_speed)

        elif(order == "Left"):
            right.on(-turning_speed)
            left.on(turning_speed)

        elif(order == "Down"):
            right.on(-speed)
            left.on(-speed)

        elif(order == "Stop"):
            right.off()
            left.off()
        
        return True
        