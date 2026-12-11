using System.IO;
using UnrealBuildTool;

public class SentienceUE5 : ModuleRules
{
    public SentienceUE5(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = ModuleRules.PCHUsageMode.UseExplicitOrSharedPCHs;
        CppStandard = CppStandardVersion.Cpp17;

        PublicDependencyModuleNames.AddRange(new string[] {
            "Core",
            "CoreUObject",
            "Engine"
        });

        string NativeRoot = Path.GetFullPath(Path.Combine(ModuleDirectory, "../../../../native"));
        PublicIncludePaths.Add(Path.Combine(NativeRoot, "include"));
        PrivateIncludePaths.Add(Path.Combine(NativeRoot, "src"));
    }
}
