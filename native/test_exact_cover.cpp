#include "exact_cover.hpp"
#include <cassert>
#include <iostream>
#include <random>

using namespace conjecturelab;
bool valid(Mask full, const std::vector<Mask>& rows, const std::vector<std::size_t>& ids) {
    Mask covered = 0;
    for (auto i : ids) {
        if (i >= rows.size() || (covered & rows[i])) return false;
        covered |= rows[i];
    }
    return covered == full;
}

int main() {
    const auto yes = exact_cover64(4, {3, 12, 6});
    assert(yes && *yes == (std::vector<std::size_t>{0, 1}));
    assert(!exact_cover64(3, {3, 6}));
    assert(exact_cover64(0, {})->empty());
    assert(exact_cover64(64, {~Mask{0}})->size() == 1);
    bool rejected = false;
    try { exact_cover64(2, {4}); } catch (const std::invalid_argument&) { rejected = true; }
    assert(rejected);
    std::mt19937 rng(42);
    for (unsigned n = 1; n <= 6; ++n) {
        const Mask full = (Mask{1} << n) - 1;
        for (int attempt = 0; attempt < 50; ++attempt) {
            std::vector<Mask> rows(7);
            for (auto& row : rows) row = 1 + rng() % full;
            bool expected = false;
            for (unsigned s = 0; s < 128; ++s) {
                std::vector<std::size_t> ids;
                for (std::size_t i = 0; i < rows.size(); ++i)
                    if ((s >> i) & 1) ids.push_back(i);
                expected |= valid(full, rows, ids);
            }
            auto actual = exact_cover64(n, rows);
            assert(actual.has_value() == expected);
            if (actual) assert(valid(full, rows, *actual));
        }
    }
    std::cout << "C++ exact cover tests passed (300 brute-force cross-checks)\n";
}
