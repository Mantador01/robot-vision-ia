Controller API
===

# The fuck is this shit?

l'application Controller API sert de passerelle entre l'application d'analyse et traitement de décisions, et les robots. Grâce à cette API, les robots peuvent recevoir des ordres venant du reste de la chaine de commande.

l'API possède aussi un client web, qui permet de visualiser des logs venant des robots, les ordres en train d'être effectuer et qui sont en attente et une remote (télécommande) qui permet de placer des ordres manuellement.

# API
> non j'ai pas fait de trucs complexes et joli, dsl, vas falloir ce contenter du pdf

Voir le fichier API.pdf

# How to build and run ?

`mkdir build`

`cd build`

`cmake ..`

`make` 
(to do everytime you update the code)

`./CrowServer`
(that runs the server)

the server should now be running!

You can connect to it at
`http://ip.of.this.computer:8080/`

# The API

check the API.pdf file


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

# If all else fails

link to the chatgpt chat that helped me to install and use this program

https://chatgpt.com/share/67bca19f-96e0-8004-873a-6877ae04005b
