# Compiler and flags
CXX = g++
CXXFLAGS = -std=c++11 -O2 -Wall -Wextra

# Source and output
SRC = main.cpp
OUT = bin/CrowServer

# Optional libraries
USE_TCMALLOC = false
USE_JEMALLOC = false

INCLUDEPATH = -I includes/

# Default linker flags
LDFLAGS =

# Add tcmalloc or jemalloc based on the flags
ifeq ($(USE_TCMALLOC), true)
    LDFLAGS += -ltcmalloc_minimal
endif

ifeq ($(USE_JEMALLOC), true)
    LDFLAGS += -ljemalloc
endif

# Default target
all: $(OUT)

# Build the executable
$(OUT): $(SRC)
	$(CXX) $(CXXFLAGS) $(INCLUDEPATH) $< -o $@ $(LDFLAGS)

# Clean build artifacts
clean:
	rm -f $(OUT)
