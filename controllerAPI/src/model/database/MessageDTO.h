#pragma once

#include <iostream>
#include <vector>
#include "../Message.h"

class MessageDTO {
private:
    std::vector<Message> messagesR1;
    std::vector<Message> messagesR2;

public:
    MessageDTO() { }

    void addMessage(Message message, int id) {
        if (id == 0) {
            messagesR1.push_back(message);
        } else {
            messagesR2.push_back(message);
        }
    }

    std::vector<Message> getMessages(int i) {
        if (i == 0) {
            return messagesR1;
        } else {
            return messagesR2;
        }
    }

    void clearMessages() {
        messagesR1.clear();
        messagesR2.clear();
    }
};