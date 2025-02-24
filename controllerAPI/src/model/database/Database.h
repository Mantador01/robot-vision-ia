#pragma once

#include <iostream>
#include <vector>
#include "MessageDTO.h"
#include "OrderDTO.h"

class Database {
private:
    static Database* instance;

    MessageDTO* messageDTO;
    OrderDTO* orderDTO;

    Database() {
        messageDTO = new MessageDTO();
        orderDTO = new OrderDTO();
    }
public:
    ~Database() {
        delete messageDTO;
        delete orderDTO;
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
};

Database* Database::instance = nullptr;