cmake_minimum_required(VERSION 3.18)
project(sentience_gdext LANGUAGES CXX)

if(NOT DEFINED GODOT_CPP_PATH)
    message(FATAL_ERROR "Set GODOT_CPP_PATH to a godot-cpp checkout matching Godot 4.3+.")
endif()

set(GODOT_PLATFORM "linux" CACHE STRING "Godot platform suffix")
set(GODOT_ARCH "x86_64" CACHE STRING "Godot architecture suffix")
add_subdirectory("${GODOT_CPP_PATH}" "${CMAKE_BINARY_DIR}/godot-cpp")

set(NATIVE_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../../core/native")
set(EXTENSION_OUTPUT_DIR
    "${CMAKE_CURRENT_SOURCE_DIR}/../SentienceDemo/addons/sentience_ai/bin")
file(MAKE_DIRECTORY "${EXTENSION_OUTPUT_DIR}")
add_library(sentience_gdext SHARED
    src/sentience_gdextension.cpp
    src/register_types.cpp
    src/sentience_npc_adapter.cpp
    "${NATIVE_ROOT}/src/sentience_core.cpp")
target_compile_features(sentience_gdext PRIVATE cxx_std_17)
target_include_directories(sentience_gdext PRIVATE "${NATIVE_ROOT}/include")
target_compile_definitions(sentience_gdext PRIVATE SENTIENCE_EXPORTS=1)
target_link_libraries(sentience_gdext PRIVATE godot-cpp)
set_target_properties(sentience_gdext PROPERTIES
    OUTPUT_NAME "sentience_gdext.${GODOT_PLATFORM}.$<LOWER_CASE:$<CONFIG>>.${GODOT_ARCH}"
    LIBRARY_OUTPUT_DIRECTORY "${EXTENSION_OUTPUT_DIR}")
