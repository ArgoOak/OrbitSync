#include <jsoncons/json.hpp>
#include <jsoncons_ext/jsonschema/jsonschema.hpp>

#include <cstdio>
#include <exception>
#include <iostream>
#include <utility>

int main()
try
{
    auto batch = jsoncons::json::parse(std::cin);
    jsoncons::jsonschema::evaluation_options options;
    options.require_format_validation(true);
    for (auto& group : batch.array_range())
    {
        const auto schema =
            jsoncons::jsonschema::make_json_schema(std::move(group.at("schema")), options);
        for (const auto& value : group.at("values").array_range())
        {
            std::cout << (schema.is_valid(value) ? '1' : '0');
        }
    }
    return 0;
}
catch (const std::exception& error)
{
    std::fprintf(stderr, "%s\n", error.what());
    return 2;
}
catch (...)
{
    return 2;
}
