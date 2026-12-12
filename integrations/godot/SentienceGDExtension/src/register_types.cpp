#include "register_types.h"

#include "godot_cpp/core/class_db.hpp"
#include "sentience_npc_adapter.h"

using namespace godot;

void initialize_sentience_module()
{
    ClassDB::register_class<SentienceNpcAdapter>();
}

void uninitialize_sentience_module()
{
}
