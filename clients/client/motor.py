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
        self.claw = MediumMotor(OUTPUT_B)
        self.canon = LargeMotor(OUTPUT_C)

        self.touch_sensor_1 = TouchSensor(INPUT_1)
        self.touch_sensor_2 = TouchSensor(INPUT_2)

        self.ultra_sonic = UltrasonicSensor(INPUT_4)

        self.seen_ball_for = 0
        self.cannot_close_claw = 0
        self.tried_closing = 0
        self.OPEN = False

        self.process_order("OPEN")


        print("go motorsHunter")
        print(self.claw.position)

    # def fetch_sensor_information(self) -> bool:
    #     print("seen_ball_for:", self.seen_ball_for, "cannot_close_claw:", self.cannot_close_claw)
    #     if self.seen_ball_for < 0 :
    #         self.seen_ball_for = 0
    #         if not self.OPEN:
    #             self.seen_ball_for = 0
    #             self.cannot_close_claw = 15
    #             self.process_order("OPEN")

    #     if self.seen_ball_for > 15 :
    #         self.seen_ball_for = 15

    #     if self.cannot_close_claw < 0 :
    #         self.cannot_close_claw = 0

    #     self.cannot_close_claw -= 1
        
    #     try:

    #         boolean = self.touch_sensor_1.is_pressed
    #         if(self.touch_sensor_2.is_pressed):
    #             spkr = Sound()
    #             spkr.play_file('../sound/imperial_march.wav', 60, 1)
    #             self.canon.on(50)
    #         else:
    #             self.canon.off()

    #         if boolean:
    #             self.seen_ball_for = 0
    #             self.cannot_close_claw = 15
    #             return "CONFIRMED"
    #         else:
    #             if self.ultra_sonic.distance_inches_continuous < 3:
    #                 self.seen_ball_for += 1

    #                 if self.seen_ball_for >= 1 and self.cannot_close_claw <= 0:
    #                     self.process_order("CLOSE")

    #                 return "SEEN"
    #             else: 
    #                 self.seen_ball_for -= 1

    #                 return "NOTHING"
    #     except Exception as e:
    #         print("Erreur capteur :", e)
    #         self.seen_ball_for -= 1
    #         return "NOTHING"

    def fetch_sensor_information(self) -> bool:
        print("seen_ball_for:", self.seen_ball_for, "cannot_close_claw:", self.cannot_close_claw)
        
        
        try:
            boolean = self.touch_sensor_1.is_pressed
            if(self.touch_sensor_2.is_pressed):
                spkr = Sound()
                spkr.play_file('../sound/imperial_march.wav', 60, 1)
                self.canon.on(50)
            else:
                self.canon.off()

            if boolean:
                self.seen_ball_for = 0
                self.cannot_close_claw = 15
                self.tried_closing = 2
                return "CONFIRMED"
            else:
                self.cannot_close_claw -= 1

                if(self.cannot_close_claw<0):
                    self.tried_closing = 0
                    self.cannot_close_claw = 0

                if(self.seen_ball_for>15):
                    self.seen_ball_for = 15

                if(self.seen_ball_for<0):
                    self.seen_ball_for = 0

                if self.ultra_sonic.distance_inches_continuous < 3:
                    if(self.tried_closing == 0):
                        self.seen_ball_for += 1

                    if self.seen_ball_for >= 1 and self.cannot_close_claw <= 0:
                        self.tried_closing = 1
                        self.seen_ball_for = 0
                        self.cannot_close_claw = 5
                        self.process_order("CLOSE")

                    if(self.tried_closing == 1 and self.cannot_close_claw < 3):
                        self.process_order("OPEN")

                    return "SEEN"
                else: 
                    self.seen_ball_for -= 1
                    self.tried_closing = 0
                    if not self.OPEN:
                        self.process_order("OPEN")
                    return "NOTHING"
        except Exception as e:
            print("Erreur capteur :", e)
            self.seen_ball_for -= 1
            self.tried_closing = 0
            if not self.OPEN:
                self.process_order("OPEN")
            return "NOTHING"

    def process_order(self, order : str) -> bool :
        print("run: ", order)
        if(order == "OPEN" and not self.OPEN):
            self.claw.on_to_position(100, 0)
            self.cannot_close_claw = 15
            self.OPEN = True

        elif(order == "CLOSE" and self.OPEN):
            self.claw.on_to_position(100, -self.claw_degree)
            self.OPEN = False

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
        
        elif(order == "SHOOT"):
            self.canon.on_for_seconds(50, 0.66)
        
        return True


class motorsThief(motors):
    def __init__(self, speed, turning_speed, arm_speed, arm_opening_degree):
        self.speed = speed
        self.turning_speed = turning_speed
        self.arm_speed = arm_speed 
        self.arm_opening_degree = arm_opening_degree 

        self.right = LargeMotor(OUTPUT_D)
        self.left = LargeMotor(OUTPUT_A)
        self.arm_A = LargeMotor(OUTPUT_C)
        # self.arm_B = LargeMotor(OUTPUT_D)
        self.arm_A.on_to_position(self.arm_speed, 0)

        self.touch_sensor_1 = TouchSensor(INPUT_1)
        self.touch_sensor_2 = TouchSensor(INPUT_2)

        self.open = False

        print("go motorsThief")
        print(self.arm_A.position)

        spkr = Sound()
        spkr.play_file('../sound/cryaboutit.wav', 60, 1)
        # print(self.arm_B.position)


    def fetch_sensor_information(self) -> str:
        try:
            if self.touch_sensor_1.is_pressed or self.touch_sensor_2.is_pressed :
                return "CONFIRMED"
            else:
                return "NOTHING"
        except Exception as e:
            print("Erreur capteur :", e)
            return "NOTHING"

    def shortest_angle_delta(self, current, target, modulo=100):
        current = current % modulo
        target = target % modulo
        delta = target - current
        if delta > modulo / 2:
            delta -= modulo
        elif delta < -modulo / 2:
            delta += modulo
        return delta

    def go_to_angle(self, motor, target_mod360, speed_sp):
        """
        Rotate the motor to 'target_mod360' (0–360) by the shortest path,
        even if motor.position has already spun past ±360°.
        """
        # 1) Read the raw position
        current = motor.position

        # 2) Build the three nearest equivalents of the target
        candidates = [target_mod360 + 360*k for k in (-1, 0, +1)]
        goal = min(candidates, key=lambda c: abs(c - current))

        print("[DEBUG] current=",current,", candidates=",candidates,", chosen goal=",goal)

        # 3) Fire off the move
        #    on_to_position(speed_sp, position_sp, block=True) will:
        #      • accelerate up to speed_sp,
        #      • travel to position_sp,
        #      • then brake (using whatever the motor.stop_action is set to)
        motor.stop_action = "hold"         # or "brake"
        motor.on_to_position(speed_sp,
                            goal,
                            True)

        # 4) Final diagnostics
        print("[DEBUG] done, motor.position=",motor.position,", state=",motor.state)

    def process_order(self, order : str) -> bool :
        print("run: ", order)
        if(order == "TURN"):
            self.open = False
            self.arm_A.on(self.arm_speed)
            # self.arm_B.on(self.arm_speed)
            print(self.arm_A.position)
            print(self.arm_A.duty_cycle)

            if(self.touch_sensor_1.is_pressed or self.touch_sensor_2.is_pressed):
                self.arm_A.off()
                # self.arm_B.off()

        elif(order == "OPEN" and self.open == False):
            self.open = True
            # deltaA = self.shortest_angle_delta(self.arm_A.position, 180)
            
            # print("position:", self.arm_A.position)
            # print("rel position:", self.arm_A.position_sp)
            try:
                self.arm_A.position_sp = 0 # 100
                self.arm_A.on_for_degrees(self.arm_speed, -90)
                # self.go_to_angle(self.arm_A, 90, self.arm_speed)
                # print(self.arm_B.position)
            except Exception as e:
                print("Erreur capteur :", e)
                return "NOTHING"

        elif(order == "MARRE"):
            self.arm_A.off()
            # self.arm_B.off()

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
    
    