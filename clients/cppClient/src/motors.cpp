// // #include <ev3dev.h>
// #include <iostream>
// #include <thread>
// #include <chrono>

// using namespace ev3dev;
// using namespace std;

// // Function to move a motor
// void move_motor(large_motor &motor, int speed, int degrees) {
//     motor.set_speed_sp(speed);  // Set speed
//     motor.set_position_sp(degrees);  // Set rotation amount
//     motor.run_to_rel_pos();  // Run motor

//     while (motor.state().size() > 0) {
//         this_thread::sleep_for(chrono::milliseconds(100)); // Wait until movement is done
//     }

//     motor.stop();
// }

// int main() {
//     // Initialize motors (change to medium_motor if needed)
//     large_motor motorA(OUTPUT_A);
//     large_motor motorB(OUTPUT_B);
//     medium_motor motorC(OUTPUT_C);
//     medium_motor motorD(OUTPUT_D);

//     // Initialize the touch sensor
//     touch_sensor touch(INPUT_1);

//     cout << "Press the touch sensor to start motor movement..." << endl;

//     // Wait for touch sensor press
//     while (!touch.is_pressed()) {
//         this_thread::sleep_for(chrono::milliseconds(100));
//     }

//     cout << "Sensor pressed! Moving motors..." << endl;

//     // Move motors
//     move_motor(motorA, 300, 360);
//     move_motor(motorB, 300, 360);
//     move_motor(motorC, 300, 360);
//     move_motor(motorD, 300, 360);

//     cout << "Motors finished moving!" << endl;

//     return 0;
// }
