#pragma once

#include <iostream>
#include <vector>

class Order {
private:
    std::string order;

public:
    Order() {
        this->order = "";
    }
    Order(std::string order) {
        this->order = order;
    }

    std::string getOrder() {
        return order;
    }
};