#pragma once
#include <bit>
#include <cstdint>
#include <optional>
#include <stdexcept>
#include <unordered_set>
#include <utility>
#include <vector>

namespace conjecturelab {
using Mask = std::uint64_t;
inline std::optional<std::vector<std::size_t>>
exact_cover64(unsigned columns, const std::vector<Mask>& rows) {
    if (columns > 64) throw std::invalid_argument("at most 64 columns");
    const Mask full = columns == 64 ? ~Mask{0} : (Mask{1} << columns) - 1;
    std::vector<std::vector<std::size_t>> index(columns);
    for (std::size_t i = 0; i < rows.size(); ++i) {
        if (!rows[i] || (rows[i] & ~full)) throw std::invalid_argument("invalid row");
        for (Mask b = rows[i]; b; b &= b - 1)
            index[std::countr_zero(b)].push_back(i);
    }
    std::unordered_set<Mask> failed;
    std::vector<std::size_t> chosen;
    auto visit = [&](auto&& self, Mask remaining) -> bool {
        if (!remaining) return true;
        if (failed.contains(remaining)) return false;
        std::vector<std::size_t> best;
        bool first = true;
        for (Mask b = remaining; b; b &= b - 1) {
            std::vector<std::size_t> choices;
            for (auto i : index[std::countr_zero(b)])
                if ((rows[i] & remaining) == rows[i]) choices.push_back(i);
            if (choices.empty()) { failed.insert(remaining); return false; }
            if (first || choices.size() < best.size()) {
                best = std::move(choices);
                first = false;
            }
        }
        for (auto i : best) {
            chosen.push_back(i);
            if (self(self, remaining ^ rows[i])) return true;
            chosen.pop_back();
        }
        failed.insert(remaining);
        return false;
    };
    if (visit(visit, full)) return chosen;
    return std::nullopt;
}
}
