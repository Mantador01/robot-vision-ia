# How to build and run ?

`mkdir build`

`cd build`

`cmake ..`

`make` 
(to do everytime you update the code)

`./CrowServer`
(that runs the server)

the server should now be running !

# Installation
> are there things missing ?

you'll need:
- Crow (C++ Web Framework)
- mstch (Mustache Templating for C++)
- Boost (Required by Crow)
- CMake (To build the project)

Crow was supposed to come with Mustache, but since it's still a work in progress, it's just way simpler to directly use Mustache

## ~~installing crow~~
This step should not be necessary if you have `crow_all.h` in includes

do this in a folder you won't mind having that in (like a download folder)

you'll need:
- A C++ compiler that supports at least C++11 (e.g., GCC, Clang, or MSVC).
- CMake for building your project.
- nlohmann/json, as Crow depends on it for JSON handling.


`git clone https://github.com/CrowCpp/Crow.git`

`cd Crow`

`mkdir build && cd build`

`cmake ..`

`make install`

> This installs Crow and its header files into your system.

## installing dependancies

**On Debian/Ubuntu:**

```
sudo apt update && sudo apt install -y \
    libboost-all-dev \
    cmake \
    g++
```

**On Arch Linux:**

```
sudo pacman -S boost cmake gcc
```

**On macOS (with Homebrew):**

```
brew install boost cmake
```

**On Windows (with vcpkg)**

```
vcpkg install boost
```

## installing mstch

**With APT (Debian/Ubuntu)**
```
sudo apt install libmstch-dev
```

**With vcpkg (Windows)**
```
vcpkg install mstch
```

## 

# If all else fails

link to the chatgpt chat that helped me install and use this program

https://chatgpt.com/share/67bca19f-96e0-8004-873a-6877ae04005b
