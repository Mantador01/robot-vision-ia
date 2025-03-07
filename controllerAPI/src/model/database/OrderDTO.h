#pragma once

#include <iostream>
#include <deque>
#include "../Order.h"

using namespace std;

class OrderDTO {
private:
    Order orderTodoR1;
    Order currentOrderR1;

    Order orderTodoR2;
    Order currentOrderR2;

public:
    OrderDTO() {
        orderTodoR1 = Order("STOP");
        orderTodoR2 = Order("STOP");
    }

    Order getCurrentOrder(int id) {
        if(id == 0) {
            return currentOrderR1;
        } else {
            return currentOrderR2;
        }
    }

    Order getOrderTodo(int id) {
        if(id == 0) {
            return orderTodoR1;
        } else {
            return orderTodoR2;
        }
    }

    void setOrderTodo(Order order, int id) {
        if(id == 0) {
            orderTodoR1 = order;
        } else {
            orderTodoR2 = order;
        }
    }

    Order goNext(int id) {
        if(id == 0) {
            currentOrderR1 = orderTodoR1;
            return currentOrderR1;
        } else {
            currentOrderR2 = orderTodoR2;
            return currentOrderR2;
        }
    }

    bool isRobotFollowingOrders(int id) {
        if(id == 0) {
            return currentOrderR1.getOrder() == orderTodoR1.getOrder();
        } else {
            return currentOrderR2.getOrder() == orderTodoR2.getOrder();
        }
    }
};