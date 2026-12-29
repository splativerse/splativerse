// Reconstruct a supplied deck's uncompressed fine map from provider sources.
// deck_source.py verifies the RGBA digest against the actual recording.
#include "graph.h"
#include "modules/weather/sheet.h"
#include <iostream>

int main(int argc, char** argv) {
    if (argc != 3) return 1;
    const std::string body = argv[2];
    const auto star = graph::keyed(std::stoull(argv[1]), "star");
    const auto node = graph::keyed(star, body);
    weather::Detail tile;
    weather::detailPixels(tile, graph::keyed(node, "bodies.column-ice-sheet/detail/1/" + body));
    std::cout.write(reinterpret_cast<const char*>(tile.pixels.data()), tile.pixels.size());
    return std::cout ? 0 : 1;
}
