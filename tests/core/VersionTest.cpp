#include <OrbitSync/Core/BuildInfo.hpp>

#include <gtest/gtest.h>

#include <fstream>
#include <string>

namespace
{
using namespace OrbitSync::Core;

TEST(BuildVersion, MatchesSource)
{
    std::ifstream file("VERSION");
    std::string expected;
    ASSERT_TRUE(std::getline(file, expected));
    EXPECT_EQ(version(), expected);
}

TEST(BuildVersion, RejectsOverflowInEachComponent)
{
    for (const auto* input : {"65536.1.2", "1.65536.2", "1.2.65536"})
    {
        SCOPED_TRACE(input);
        const auto result = parseVersion(input);
        ASSERT_FALSE(result.has_value());
        EXPECT_EQ(result.error().code, ErrorCode::InvalidFormat);
        EXPECT_EQ(describe(result.error().code).id, "CORE-1002");
    }
}
}
