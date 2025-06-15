import socket
from time import sleep
from ev3dev2.motor import LargeMotor, MediumMotor, SpeedPercent, MoveTank
from ev3dev2.motor import OUTPUT_A, OUTPUT_B, OUTPUT_C, OUTPUT_D
from ev3dev2.sensor.lego import TouchSensor
from ev3dev2.sensor.lego import UltrasonicSensor
from ev3dev2.sensor import INPUT_1, INPUT_2, INPUT_3, INPUT_4
from ev3dev2.sound import Sound


class motors:
    def __init__(self):
        print("go fake motors")

    def fetch_sensor_information(self) -> bool:
        print("nope")

    def process_order(self, order : str) -> bool:
        print("nope")
        
    

class motorsHunter(motors):
    def __init__(self, speed, turning_speed, claw_degree):
        self.speed = speed
        self.turning_speed = turning_speed
        self.claw_degree = claw_degree 

        self.right = LargeMotor(OUTPUT_A)
        self.left = LargeMotor(OUTPUT_D)
        self.claw = MediumMotor(OUTPUT_C)
        self.canon = LargeMotor(OUTPUT_B)

        self.touch_sensor_1 = TouchSensor(INPUT_1)
        self.touch_sensor_2 = TouchSensor(INPUT_2)

        self.ultra_sonic = UltrasonicSensor(INPUT_4)

        print("go motorsHunter")
        print(self.claw.position)

    def fetch_sensor_information(self) -> bool:
        try:

            boolean = self.touch_sensor_1.is_pressed
            if(self.touch_sensor_2.is_pressed):
                spkr = Sound()
                spkr.play_file('../sound/downer_noise.wav', 80, 1)
                self.canon.on(100)
            else:
                self.canon.off()

            if boolean:
                return "CONFIRMED"
            else:
                if self.ultra_sonic.distance_inches_continuous < 3:
                    return "SEEN"
                else: 
                    return "NOTHING"
        except Exception as e:
            print("Erreur capteur :", e)
            return "NOTHING"

    def process_order(self, order : str) -> bool :
        print("run: ", order)
        if(order == "OPEN"):
            self.claw.on_to_position(100, 0)

        elif(order == "CLOSE"):
            self.claw.on_to_position(100, -self.claw_degree)

        elif(order == "Up"):
            self.right.on(-self.speed)
            self.left.on(-self.speed)

        elif(order == "Right"):
            self.right.on(self.turning_speed)
            self.left.on(-self.turning_speed)

        elif(order == "Left"):
            self.right.on(-self.turning_speed)
            self.left.on(self.turning_speed)

        elif(order == "Down"):
            self.right.on(self.speed)
            self.left.on(self.speed)

        elif(order == "Stop"):
            self.right.off()
            self.left.off()
        
        return True


class motorsThief(motors):
    def __init__(self, speed, turning_speed, arm_speed, arm_opening_degree):
        self.speed = speed
        self.turning_speed = turning_speed
        self.arm_speed = arm_speed 
        self.arm_opening_degree = arm_opening_degree 

        self.right = LargeMotor(OUTPUT_B)
        self.left = LargeMotor(OUTPUT_A)
        self.arm_A = LargeMotor(OUTPUT_C)
        self.arm_B = LargeMotor(OUTPUT_D)

        self.touch_sensor_1 = TouchSensor(INPUT_1)
        self.touch_sensor_2 = TouchSensor(INPUT_2)

        self.open = False

        print("go motorsThief")
        print(self.arm_A.position)
        print(self.arm_B.position)


    def fetch_sensor_information(self) -> str:
        try:
            if self.touch_sensor_1.is_pressed or self.touch_sensor_2.is_pressed :
                return "FULL"
            else:
                return "NOTFULL"
        except Exception as e:
            print("Erreur capteur :", e)
            return "NOTFULL"

    def shortest_angle_delta(self, current, target, modulo=360):
        current = current % modulo
        target = target % modulo
        delta = target - current
        if delta > modulo / 2:
            delta -= modulo
        elif delta < -modulo / 2:
            delta += modulo
        return delta

    def process_order(self, order : str) -> bool :
        print("run: ", order)
        if(order == "TURN"):
            self.open = False
            self.arm_A.on(self.arm_speed)
            self.arm_B.on(self.arm_speed)

            if(self.touch_sensor_1.is_pressed or self.touch_sensor_2.is_pressed):
                self.arm_A.off()
                self.arm_B.off()

        elif(order == "OPEN" and self.open == False):
            self.open = True
            deltaA = self.shortest_angle_delta(self.arm_A.position, 180)
            deltaB = self.shortest_angle_delta(self.arm_B.position, 180)
            self.arm_A.on_for_degrees(20, -deltaA)
            self.arm_B.on_for_degrees(20, -deltaA)
            # self.arm_A.on_for_degrees(self.arm_speed, -self.arm_opening_degree)
            # self.arm_B.on_for_degrees(self.arm_speed, -self.arm_opening_degree)
            print(self.arm_A.position)
            print(self.arm_B.position)

        elif(order == "MARRE"):
            self.arm_A.off()
            self.arm_B.off()

        elif(order == "Up"):
            self.right.on(-self.speed)
            self.left.on(-self.speed)

        elif(order == "Right"):
            self.right.on(self.turning_speed)
            self.left.on(-self.turning_speed)

        elif(order == "Left"):
            self.right.on(-self.turning_speed)
            self.left.on(self.turning_speed)

        elif(order == "Down"):
            self.right.on(self.speed)
            self.left.on(self.speed)

        elif(order == "Stop"):
            self.right.off()
            self.left.off()
        
        return True
    
    