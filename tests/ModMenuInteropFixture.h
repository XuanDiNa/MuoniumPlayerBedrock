#pragma once
#include <array>
#include <filesystem>
#include <stdexcept>

// Independent fixture addresses from the two exact DLL reviews. These are not
// imported from production: the tests must catch a wrong production profile.
struct ModMenuInteropFixture {
    std::array<std::size_t,4> callbacks;
    std::array<std::size_t,4> originals;
};
inline ModMenuInteropFixture ModMenuFixture(std::filesystem::path const& path) {
    if(std::filesystem::file_size(path)==2201088)
        return {{0xb4ba0,0xb4c30,0xb4cd0,0xb4db0},{0x209fe8,0x209ff0,0x209ff8,0x20a000}};
    if(std::filesystem::file_size(path)==2215936)
        return {{0xb8d40,0xb8dd0,0xb8e70,0xb8f50},{0x20db18,0x20db20,0x20db28,0x20db30}};
    throw std::runtime_error("unreviewed ModMenu fixture size");
}
