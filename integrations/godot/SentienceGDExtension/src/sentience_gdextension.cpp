#include "register_types.h"

#include "godot_cpp/godot.hpp"

using namespace godot;

extern "C" {
GDExtensionBool GDE_EXPORT sentience_gdext_init(
    GDExtensionInterfaceGetProcAddress get_proc_address,
    GDExtensionClassLibraryPtr library,
    GDExtensionInitialization* initialization)
{
    GDExtensionBinding::InitObject init_object(
        get_proc_address, library, initialization);
    init_object.register_initializer(initialize_sentience_module);
    init_object.register_terminator(uninitialize_sentience_module);
    init_object.set_minimum_library_initialization_level(
        MODULE_INITIALIZATION_LEVEL_SCENE);
    return init_object.init();
}
}
