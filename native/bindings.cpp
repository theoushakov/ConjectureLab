#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "exact_cover.hpp"

PYBIND11_MODULE(_native, m) {
    m.doc() = "Optional C++20 exact-cover backend";
    m.def("exact_cover64", &conjecturelab::exact_cover64,
          pybind11::call_guard<pybind11::gil_scoped_release>());
}
