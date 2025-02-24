#pragma once

#include <iostream>
#include <deque>
#include "../Order.h"

using namespace std;

class OrderDTO {
private:
    Order currentOrderR1;
    Order currentOrderR2;
    Order nextOrderR1;
    Order nextOrderR2;

public:
    OrderDTO() {}

    void setNextOrder(Order order, int id) {
        cout << order.getOrder() << " " << id << endl;
        if(id == 0) {
            nextOrderR1 = order;
            cout << nextOrderR1.getOrder() << endl;
        } else {
            nextOrderR2 = order;
            cout << nextOrderR2.getOrder() << endl;
        }
    }

    Order getCurrentOrder(int id) {
        if(id == 0) {
            return currentOrderR1;
        } else {
            return currentOrderR2;
        }
    }

    Order getNextOrder(int id) {
        if(id == 0) {
            return nextOrderR1;
        } else {
            return nextOrderR2;
        }
    }

    void setCurrent(int id) {
        if(id == 0) {
            currentOrderR1 = nextOrderR1;
            nextOrderR1 = Order();
        } else {
            currentOrderR2 = nextOrderR2;
            nextOrderR2 = Order();
        }
    }
};