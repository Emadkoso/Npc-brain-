# Compatibility Matrix

## ملخص بالعربية

تلخص المصفوفة التوافق والتحقق المتاح. Unity هو المحرك المدعوم رسميًا الوحيد؛ أما Unreal وGodot فشيفرتهما مجتمعية ومصدرية فقط ولم تُتحقق وقت التشغيل.

| Component | Supported/source target | Current validation |
|---|---|---|
| Native C++ core | C++17 | **RUNTIME TESTED** through native C consumer and ASan/LSan |
| C ABI adapter | ABI major 1, minor 0 | Native public API tested; .NET wrapper layout tested |
| Python interface | Python 3.9+ | 63 tests passed in Python 3.12 test environment |
| Unity | Package source targeting 2021.3+ | **SOURCE ONLY**; no Unity Editor installed |
| Unity native binary | Linux x86_64 | Managed C# consumer loaded and executed the packaged binary |
| Unreal Engine | Plugin source targeting UE5 | **SOURCE ONLY**; no UnrealBuildTool/UHT/Editor |
| Godot | GDExtension source targeting 4.3+ | **SOURCE ONLY**; no Godot/CMake/godot-cpp |
| Godot 2D | `Node2D`/`CharacterBody2D` adapter source | Not runtime-tested |
| Godot 3D | `Node3D`/`CharacterBody3D` | Not implemented |

The native Linux binary and source do not imply Unity runtime validation.
Engine versions and actual runtime behavior are not claimed until their native
toolchains perform build and Play/PIE validation.
Unity is the only officially supported engine. Unreal and Godot rows describe
community-maintained, source-level material without runtime verification.
