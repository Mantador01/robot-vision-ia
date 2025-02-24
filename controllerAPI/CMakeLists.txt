cmake_minimum_required(VERSION 3.10)
project(CrowServer)

set(CMAKE_CXX_STANDARD 11)
set(CMAKE_CXX_FLAGS "-Wall -Wextra")

# Add Crow header-only library
include_directories(./includes)

# Add the main executable
add_executable(CrowServer src/main.cpp)

find_package(mstch)
target_link_libraries(CrowServer mstch::mstch)



