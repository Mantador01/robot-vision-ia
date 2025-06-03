cmake_minimum_required(VERSION 3.10)
project(RobotClient)

set(CMAKE_CXX_STANDARD 11)
set(CMAKE_CXX_FLAGS "-Wall -Wextra")

# Find IXWebSocket
find_package(ixwebsocket REQUIRED)

# Find system threads
find_package(Threads REQUIRED) 

# Add all source files
set(SOURCES
    src/motors.cpp
    src/websocket_client.cpp
)

# Create the executable
add_executable(RobotClient ${SOURCES})

# Include directories
target_link_libraries(RobotClient PRIVATE ixwebsocket::ixwebsocket Threads::Threads ev3dev)
