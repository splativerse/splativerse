// Fixed-stock sensitivity probe. Only terrain relief varies across guide draws.
#include <substrate/placement.h>
#include <iostream>

int main() {
    constexpr double width = 128;
    const auto sizes = substrate::exampleScenario();
    const double unitArea = M_PI / 4 * std::pow(sizes.diameterM[0] / width, 2);
    // Eight proposals and an unresolved half disk. The sampled squares
    // overlap, so these independent experiments cannot be summed as stock.
    const double stock = 8.5 * unitArea;
    const graph::Point point{"probe", {}, 0, width / 2, 64., "regional", "1"};
    int index;
    while (std::cin >> index) {
        substrate::Relief h;
        if (!(std::cin >> h.centreM) || !(h.centreM > 0)) return 1;
        for (double& z : h.edgesM)
            if (!(std::cin >> z) || !(z > 0)) return 1;
        const auto& e = h.edgesM;
        const double grade = std::hypot(e[1]-e[0], e[3]-e[2]) / width;
        const substrate::Cell cell{std::to_string(index), width, h};
        const substrate::SurfaceEstimate site{point,point.frame,1,"mineral","solid",grade,
                                              std::vector<double>{1-stock,0,stock,0,0}};
        const auto result = substrate::place(cell,site,sizes,{8,0,0});
        if (!result.residualCover ||
            std::abs((*result.residualCover)[2]+unitArea*result.fragments.size()-stock)>1e-12)
            return 1;
        for (const auto& part : result.fragments) std::cout << part.id << ' ';
        std::cout << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
