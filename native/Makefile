CXX := g++
CXXFLAGS := -O3 -std=c++17 -fPIC -Wall -Wextra -Werror=return-type -Iinclude
LDFLAGS := -shared

BUILD_DIR := build
TARGET := $(BUILD_DIR)/libsentience_core.so

all: $(TARGET)

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(TARGET): src/sentience_core.cpp src/sentience_core.hpp include/sentience_c_api.h | $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) $(LDFLAGS) src/sentience_core.cpp -o $(TARGET)

clean:
	rm -rf $(BUILD_DIR)

.PHONY: all clean
