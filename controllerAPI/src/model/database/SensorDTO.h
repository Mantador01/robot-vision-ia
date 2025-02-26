#pragma once

#include <iostream>
#include <string>
#include <map>

using namespace std;

class SensorDTO {
private:
    map<string, string> sensorsR1; // <sensorName, sensorValue>
    map<string, string> sensorsR2; 

public:
    SensorDTO() {}

    void setSensor(string sensorName, string sensorValue, int id) {
        if(id == 0) {
            sensorsR1[sensorName] = sensorValue;
        } else {
            sensorsR2[sensorName] = sensorValue;
        }
    }

    string getSensorValue(string sensorName, int id) {
        if(id == 0) {
            return sensorsR1[sensorName];
        } else {
            return sensorsR2[sensorName];
        }
    }

    map<string, string> getSensors(int id) {
        if(id == 0) {
            return sensorsR1;
        } else {
            return sensorsR2;
        }
    }
};