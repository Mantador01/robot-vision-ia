#pragma once

#include <iostream>
#include <vector>
#include "MessageDTO.h"
#include "OrderDTO.h"
#include "SensorDTO.h"

class Database {
private:
    static Database* instance;

    MessageDTO* messageDTO;
    OrderDTO* orderDTO;
    SensorDTO* sensorDTO;

    Database() {
        messageDTO = new MessageDTO();
        orderDTO = new OrderDTO();
        sensorDTO = new SensorDTO();
    }
public:
    ~Database() {
        delete messageDTO;
        delete orderDTO;
        delete sensorDTO;
    }

    static Database* getInstance() {
        if (instance == nullptr) {
            instance = new Database();
        }
        return instance;
    }

    MessageDTO* getMessageDTO() {
        return messageDTO;
    }
    OrderDTO* getOrderDTO() {
        return orderDTO;
    }
    SensorDTO* getSensorDTO() {
        return sensorDTO;
    }
};

Database* Database::instance = nullptr;