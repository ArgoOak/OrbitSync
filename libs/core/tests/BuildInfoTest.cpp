#include <OrbitSync/Core/BuildInfo.hpp>

#include <iostream>

int main(int argc, char* argv[])
try
{
    const auto info = OrbitSync::Core::buildInfo();
    const auto version = OrbitSync::Core::version();
    std::cout << "Version=" << version << " C++=" << info.cppStandard
              << " MSVC=" << info.compilerVersion << " debugRuntime=" << std::boolalpha
              << info.debugRuntime << '\n';

#ifdef _DEBUG
    constexpr bool EXPECT_DEBUG = true;
#else
    constexpr bool EXPECT_DEBUG = false;
#endif
    const bool matches = info.cppStandard == __cplusplus && info.cppStandard >= 202302L
                         && info.compilerVersion == _MSC_FULL_VER
                         && info.debugRuntime == EXPECT_DEBUG;
    return matches && argc == 2 && version == argv[1] ? 0 : 1;
}
catch (...)
{
    return 2;
}
