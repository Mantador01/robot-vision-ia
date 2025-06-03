#include "crow_all.h"
#include <mstch/mstch.hpp>
#include <iostream>
#include <mutex>
#include <set>

#include "model/database/Database.h"
#include "model/database/MessageDTO.h"
#include "model/database/OrderDTO.h"

using namespace std;

std::set<crow::websocket::connection*> clients;
std::mutex clients_mutex;

void broadcast(const std::string& message) {
    std::lock_guard<std::mutex> lock(clients_mutex);
    for (auto* client : clients) {
        client->send_text(message);
    }
}

std::string readFile(const std::string& filePath) {
    std::ifstream file("../" + filePath);
    if (!file) {
        throw std::runtime_error("Could not open file: " + filePath);
    }
    
    std::ostringstream ss;
    ss << file.rdbuf();  // Read the entire file into the stringstream
    return ss.str();     // Convert to std::string and return
}

int main() {
    crow::SimpleApp app; // Create the Crow application

    // Define a basic GET endpoint
    CROW_ROUTE(app, "/")([]() {
        return "Hello, World!";
    });

//* =============================================================================
//* LOGS
//* =============================================================================

    CROW_ROUTE(app, "/client/logs")
    ([]() {
        std::string view = readFile("templates/logPage.html");

        Database* db = Database::getInstance();
        vector<Message> messagesR1 = db->getMessageDTO()->getMessages(0);
        vector<Message> messagesR2 = db->getMessageDTO()->getMessages(1);

        mstch::map context;
        
        mstch::array logs1;
        mstch::array logs2;

        for(Message message : messagesR1) {
            logs1.push_back(
                mstch::map{
                    {"content", std::string{message.getMessage()}}, 
                    {"type", std::string{message.getType() == MessageType::INFO ? "info" : "error"}}
                }
            );
        }
        for(Message message : messagesR2) {
            logs2.push_back(
                mstch::map{
                    {"content", std::string{message.getMessage()}}, 
                    {"type", std::string{message.getType() == MessageType::INFO ? "info" : "error"}}
                }
            );
        }

        context["logsRobot1"] = logs1;
        context["logsRobot2"] = logs2;

        return mstch::render(view, context);
    });

    CROW_ROUTE(app, "/logs").methods("POST"_method)
    ([](const crow::request& req) {
        auto body = crow::json::load(req.body);
        if (!body) {
            return crow::response(400, "Invalid JSON");
        }

        Database* db = Database::getInstance();
        MessageDTO* messageDTO = db->getMessageDTO();

        if(body["type"].s() == "info")
            messageDTO->addMessage(Message(std::string{body["content"].s()}, MessageType::INFO), body["id"].i());
        else
            messageDTO->addMessage(Message(std::string{body["content"].s()}, MessageType::ERROR), body["id"].i());

        return crow::response(204);
    });

    CROW_ROUTE(app, "/logs/clear").methods("DELETE"_method)
    ([]() {
        Database* db = Database::getInstance();
        MessageDTO* messageDTO = db->getMessageDTO();

        messageDTO->clearMessages();

        return 204;
    });

//* =============================================================================
//* Order
//* =============================================================================

    //? websocket
    // CROW_ROUTE(app, "/ws")
    //     .websocket()
    //     .onopen([](crow::websocket::connection& conn) {
    //         std::lock_guard<std::mutex> lock(clients_mutex);
    //         clients.insert(&conn);
    //         std::cout << "New WebSocket connection! [" << clients.size() << "]\n";
    //     })
    //     .onclose([](crow::websocket::connection& conn, const std::string& reason) {
    //         std::lock_guard<std::mutex> lock(clients_mutex);
    //         clients.erase(&conn);
    //         std::cout << "WebSocket closed: " << reason << "\n";
    //     })
    //     .onmessage([](crow::websocket::connection& conn, const std::string& data, bool is_binary) {
    //         std::cout << "Received message: " << data << "\n";
    //         // Optionally process incoming data from the client
    //     });

    CROW_ROUTE(app, "/client/order")
    ([]() {
        std::string view = readFile("templates/orderPage.html");

        Database* db = Database::getInstance();

        mstch::map context;

        context["orderTodoR1"] = db->getOrderDTO()->getOrderTodo(0).getOrder();
        context["currentOrderR1"] = db->getOrderDTO()->getCurrentOrder(0).getOrder();
        context["orderTodoR2"] = db->getOrderDTO()->getOrderTodo(1).getOrder();
        context["currentOrderR2"] = db->getOrderDTO()->getCurrentOrder(1).getOrder();

        context["followingOrdersR1"] = db->getOrderDTO()->isRobotFollowingOrders(0);
        context["followingOrdersR2"] = db->getOrderDTO()->isRobotFollowingOrders(1);

        return mstch::render(view, context);
    });

    CROW_ROUTE(app, "/client/remote")
    ([]() {
        std::string view = readFile("static/remote.html");

        return view;
    });

    CROW_ROUTE(app, "/client/remoteWS")
    ([]() {
        std::string view = readFile("static/remoteSocket.html");

        return view;
    });

    CROW_ROUTE(app, "/order/<int>").methods("GET"_method)
    ([](int id) {
        Database* db = Database::getInstance();
        OrderDTO* orderDTO = db->getOrderDTO();

        crow::json::wvalue json;
        json["oldCurrentOrder"] = orderDTO->getCurrentOrder(id).getOrder();
        json["orderTodo"] = orderDTO->getOrderTodo(id).getOrder();

        orderDTO->goNext(id);

        return json;
    });

    // CROW_ROUTE(app, "/order/no-update/<int>").methods("GET"_method)
    // ([](int id) {
    //     Database* db = Database::getInstance();
    //     OrderDTO* orderDTO = db->getOrderDTO();

    //     crow::json::wvalue json;
    //     json["currentOrder"] = orderDTO->getCurrentOrder(id).getOrder();
    //     json["orderTodo"] = orderDTO->getOrderTodo(id).getOrder();

    //     return json;
    // });

    // CROW_ROUTE(app, "/order").methods(crow::HTTPMethod::POST)([](const crow::request& req) {
    //     auto body = crow::json::load(req.body);
    //     if (!body) {
    //         return crow::response(400, "Invalid JSON");
    //     }

    //     std::string order_data = "{\"order\": \"" + 
    //         std::string(body["order"].s()) + "\", \"id\": " +
    //         std::to_string(body["id"].i()) + "}";

    //     /*
    //     {
    //         "order": "FORWARD"
    //         "id": 0
    //     }
    //     */


    //     std::cout << "New order received: " << order_data << "\n";

    //     // Broadcast the order to all connected WebSocket clients
    //     broadcast(order_data);

    //     return crow::response(200, "Order received");
    // });

    CROW_ROUTE(app, "/order").methods("POST"_method)
    ([](const crow::request& req) {
        auto body = crow::json::load(req.body);
        if (!body) {
            return crow::response(400, "Invalid JSON");
        }

        Database* db = Database::getInstance();
        OrderDTO* orderDTO = db->getOrderDTO();


        orderDTO->setOrderTodo(Order(std::string{body["order"].s()}), body["id"].i());

        return crow::response(204);
    });

//* =============================================================================
//* Sensor
//* =============================================================================

    CROW_ROUTE(app, "/client/sensor").methods("GET"_method)
    ([]() {
        Database* db = Database::getInstance();
        SensorDTO* sensorDTO = db->getSensorDTO();

        std::string view = readFile("templates/sensorPage.html");
        mstch::map context;

        mstch::array sensorsR1;
        mstch::array sensorsR2;

        for(const auto& [key, value] : sensorDTO->getSensors(0)) {
            sensorsR1.push_back(
                mstch::map{
                    {"sensor", key}, 
                    {"value", value}
                }
            );
        }
        for(const auto& [key, value] : sensorDTO->getSensors(1)) {
            sensorsR2.push_back(
                mstch::map{
                    {"sensor", key}, 
                    {"value", value}
                }
            );
        }

        context["sensorsR1"] = sensorsR1;
        context["sensorsR2"] = sensorsR2;

        return mstch::render(view, context);;
    });

    CROW_ROUTE(app, "/sensor/<int>").methods("GET"_method)
    ([](int id) {
        Database* db = Database::getInstance();
        SensorDTO* sensorDTO = db->getSensorDTO();

        crow::json::wvalue jsonData;
        for (const auto& [key, value] : sensorDTO->getSensors(id)) {
            jsonData[key] = value;
        }

        return jsonData;
    });

    CROW_ROUTE(app, "/sensors/<int>").methods("POST"_method)
    ([](const crow::request& req, int id) {
        auto body = crow::json::load(req.body);
        if (!body) {
            return crow::response(400, "Invalid JSON");
        }

        Database* db = Database::getInstance();
        SensorDTO* sensorDTO = db->getSensorDTO();

        for (auto it = body.begin(); it != body.end(); ++it) {
            sensorDTO->setSensor(it->key(), it->s(), id);
        }

        return crow::response(204);
    });


//* =============================================================================
//* Static
//* =============================================================================

    CROW_ROUTE(app, "/static/style.css")([] {
        std::string css = readFile("static/style.css");
        if (css.empty()) {
            return crow::response(404);
        }
        crow::response res(css);
        res.set_header("Content-Type", "text/css");  // Tell browser it's CSS
        return res;
    });

    CROW_ROUTE(app, "/static/remoteStyle.css")([] {
        std::string css = readFile("static/remoteStyle.css");
        if (css.empty()) {
            return crow::response(404);
        }
        crow::response res(css);
        res.set_header("Content-Type", "text/css");  // Tell browser it's CSS
        return res;
    });

    // Start the server on port 8080
    app.port(8080).multithreaded().run();
}