#include <iostream>
#include <ixwebsocket/IXWebSocketServer.h>
#include <nlohmann/json.hpp>

using json = nlohmann::json;

int main() {
    int port = 8880; // Choose a port
    ix::WebSocketServer server(port);

    server.setOnClientMessageCallback(
        [](std::shared_ptr<ix::ConnectionState> connectionState, 
           ix::WebSocket& client, 
           const ix::WebSocketMessagePtr& msg) 
        {
            if (msg->type == ix::WebSocketMessageType::Open) {
                std::cout << "New connection established!" << std::endl;
            } 
            else if (msg->type == ix::WebSocketMessageType::Message) {
                std::cout << "Received message: " << msg->str << std::endl;

                // Parse the JSON message
                try {
                    json received = json::parse(msg->str);
                    std::string order = received["order"];

                    std::cout << "order: " << order << std::endl;

                    // Send a confirmation response
                    // client.send("Command received: " + command);
                } catch (const std::exception& e) {
                    std::cerr << "Error parsing JSON: " << e.what() << std::endl;
                    client.send("Invalid JSON format");
                }
            }
        }
    );

    server.listen();
    server.start();
    
    std::cout << "WebSocket server running on port " << port << std::endl;
    std::cin.get(); // Wait to exit
    server.stop();
    return 0;
}
