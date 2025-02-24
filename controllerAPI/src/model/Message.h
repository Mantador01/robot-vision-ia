#pragma once

#include <iostream>

enum MessageType {
    INFO,
    ERROR
};

class Message {
private:
    std::string message;
    MessageType type;
public:
    Message(std::string message, MessageType type) {
        this->message = message;
        this->type = type;
    }

    std::string getMessage() {
        return message;
    }
    MessageType getType() {
        return type;
    }
};